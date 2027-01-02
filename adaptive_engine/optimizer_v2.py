from math import lcm

from z3 import Int, If, Sum, Or, Optimize, sat, unsat

from adaptive_engine.recovery_budget import (
    MODES,
    reserved_cost,
    evaluate_recovery_budget
)

from adaptive_engine.reliability import expected_loss


class RecoveryAwareOptimizer:

    def __init__(
        self,
        tasks,
        cpu_budget=95,
        memory_budget=2048,
        energy_budget=100,
        minimum_protected=None
    ):

        self.tasks = list(tasks)

        if not self.tasks:
            raise ValueError("Empty workload")

        if len({t.name for t in self.tasks}) != len(self.tasks):
            raise ValueError("Duplicate task names")

        self.minimum_protected = set(
            minimum_protected or []
        )

        if not self.minimum_protected <= {
            t.name for t in self.tasks
        }:
            raise ValueError("Unknown protected task")

        self.cpu_budget = cpu_budget
        self.memory_budget = memory_budget
        self.energy_budget = energy_budget

        self.horizon = lcm(
            *(t.period for t in self.tasks)
        )

        if self.horizon > 100000:
            raise ValueError("Hyperperiod too large")

    def optimize(self, probabilities, required_observation=None):

        if (
            required_observation is not None
            and required_observation not in {
                t.name for t in self.tasks
            }
        ):
            raise ValueError("Unknown observation task")

        solver = Optimize()
        modes = list(MODES)

        variables = [
            Int(f"v2_mode_{i}")
            for i in range(len(self.tasks))
        ]

        cpu = []
        memory = []
        energy = []
        losses = []

        for task, variable in zip(
            self.tasks, variables
        ):

            solver.add(variable >= 0)
            solver.add(variable < len(modes))

            if task.name in self.minimum_protected:
                solver.add(
                    variable != modes.index("NONE")
                )

            if task.name == required_observation:
                solver.add(variable != modes.index("NONE"))

            p = probabilities.get(task.name, 0.05)
            releases = self.horizon // task.period

            for index, mode in enumerate(modes):

                cost = reserved_cost(task, mode)

                if cost > task.deadline:
                    solver.add(variable != index)

                cpu.append(
                    If(variable == index,
                       cost * releases, 0)
                )

                memory.append(
                    If(variable == index,
                       MODES[mode][1], 0)
                )

                energy.append(
                    If(variable == index,
                       cost * releases * 100, 0)
                )

                loss = round(
                    expected_loss(p, mode) * 1000000
                )

                loss *= int(task.criticality)
                loss *= releases

                losses.append(
                    If(variable == index, loss, 0)
                )

        solver.add(
            Sum(cpu) * 100
            <= self.cpu_budget * self.horizon
        )

        solver.add(
            Sum(memory) <= self.memory_budget
        )

        solver.add(
            Sum(energy)
            <= self.energy_budget * self.horizon
        )

        solver.minimize(Sum(losses))
        solver.minimize(Sum(cpu))
        solver.minimize(Sum(memory))

        rejected = 0

        while True:

            status = solver.check()

            if status != sat:
                return {
                    "status": (
                        "INFEASIBLE" if status == unsat
                        else "UNKNOWN"
                    )
                }

            model = solver.model()

            selected = [
                model.eval(v).as_long()
                for v in variables
            ]

            configuration = {
                task.name: modes[index]
                for task, index in zip(
                    self.tasks, selected
                )
            }

            resources = evaluate_recovery_budget(
                self.tasks,
                configuration,
                self.cpu_budget,
                self.memory_budget,
                self.energy_budget
            )

            if resources["feasible"]:

                return {
                    "status": "OPTIMAL",
                    "configuration": configuration,
                    "modelled_loss": (
                        model.eval(Sum(losses)).as_long()
                        / 1000000
                    ),
                    "rejected_configurations": rejected,
                    **resources
                }

            solver.add(Or(*[
                v != index
                for v, index in zip(
                    variables, selected
                )
            ]))

            rejected += 1
