from dataclasses import dataclass, replace
from math import lcm

from z3 import (
    Int, If, Sum, Or,
    Optimize, sat, unsat
)

from core.scheduler import Scheduler

from adaptive_engine.profiles import (
    ProtectionMode,
    PROFILES,
    execution_cost
)


@dataclass(frozen=True)
class ResourceBudget:
    cpu_percent: int = 95
    memory_bytes: int = 2048
    energy_units: int = 1000

    def __post_init__(self):
        if not 0 < self.cpu_percent <= 100:
            raise ValueError("Invalid CPU budget")

        if self.memory_bytes < 0:
            raise ValueError("Invalid memory budget")

        if self.energy_units < 0:
            raise ValueError("Invalid energy budget")


class AdaptiveOptimizer:

    def __init__(self, tasks, budget):
        self.tasks = list(tasks)
        self.budget = budget

        if not self.tasks:
            raise ValueError("Empty workload")

        if len({t.name for t in self.tasks}) != len(self.tasks):
            raise ValueError("Duplicate task names")

        self.horizon = lcm(
            *(task.period for task in self.tasks)
        )

        if self.horizon > 100000:
            raise ValueError("Hyperperiod too large")

    @staticmethod
    def energy_cost(task, mode):
        profile = PROFILES[mode]

        return (
            task.execution_time
            * profile.energy_percent
        )

    def optimize(self, risk_weights=None):

        risk_weights = risk_weights or {}

        solver = Optimize()

        variables = [
            Int(f"protection_{i}")
            for i in range(len(self.tasks))
        ]

        cpu_terms = []
        memory_terms = []
        energy_terms = []
        utility_terms = []

        for task, variable in zip(
            self.tasks, variables
        ):
            solver.add(variable >= 0)
            solver.add(variable <= 3)

            risk = risk_weights.get(task.name, 1)

            if not isinstance(risk, int) or not 1 <= risk <= 10:
                raise ValueError("Invalid risk weight")

            releases = self.horizon // task.period

            for mode, profile in PROFILES.items():

                cost = execution_cost(task, mode)

                if cost > task.deadline:
                    solver.add(variable != int(mode))

                cpu_terms.append(
                    If(
                        variable == int(mode),
                        cost * releases,
                        0
                    )
                )

                memory_terms.append(
                    If(
                        variable == int(mode),
                        profile.memory_bytes,
                        0
                    )
                )

                energy_terms.append(
                    If(
                        variable == int(mode),
                        self.energy_cost(task, mode)
                        * releases,
                        0
                    )
                )

                utility_terms.append(
                    If(
                        variable == int(mode),
                        int(task.criticality)
                        * risk
                        * profile.score,
                        0
                    )
                )

        total_cpu = Sum(cpu_terms)
        total_memory = Sum(memory_terms)
        total_energy = Sum(energy_terms)
        total_utility = Sum(utility_terms)

        solver.add(
            total_cpu * 100
            <= self.budget.cpu_percent
            * self.horizon
        )

        solver.add(
            total_memory <= self.budget.memory_bytes
        )

        solver.add(
            total_energy
            <= self.budget.energy_units
            * self.horizon
        )

        solver.maximize(total_utility)
        solver.minimize(total_cpu)
        solver.minimize(total_memory)
        solver.minimize(total_energy)

        rejected = 0

        while True:

            status = solver.check()

            if status != sat:
                return {
                    "status": (
                        "INFEASIBLE"
                        if status == unsat
                        else "UNKNOWN"
                    ),
                    "rejected_configurations": rejected
                }

            model = solver.model()

            selected = [
                model.eval(v).as_long()
                for v in variables
            ]

            protected_tasks = [
                replace(
                    task,
                    execution_time=execution_cost(
                        task,
                        ProtectionMode(mode)
                    )
                )
                for task, mode in zip(
                    self.tasks, selected
                )
            ]

            scheduler = Scheduler(
                protected_tasks,
                policy="criticality"
            )

            schedule = scheduler.run(self.horizon)

            misses = sum(
                stats["missed"]
                for stats in schedule["tasks"].values()
            )

            if misses == 0:
                break

            # Reject configurations that miss deadlines.

            solver.add(Or(*[
                variable != mode
                for variable, mode in zip(
                    variables, selected
                )
            ]))

            rejected += 1

        configuration = {
            task.name: ProtectionMode(mode).name
            for task, mode in zip(
                self.tasks, selected
            )
        }

        return {
            "status": "OPTIMAL",
            "configuration": configuration,

            "utility": model.eval(
                total_utility
            ).as_long(),

            "cpu_percent": (
                model.eval(total_cpu).as_long()
                * 100 / self.horizon
            ),

            "memory_bytes": model.eval(
                total_memory
            ).as_long(),

            "energy_units": (
                model.eval(total_energy).as_long()
                / self.horizon
            ),

            "deadline_misses": misses,
            "hyperperiod_ms": self.horizon,
            "rejected_configurations": rejected
        }
