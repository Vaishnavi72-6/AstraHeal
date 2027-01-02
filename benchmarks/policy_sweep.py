from math import lcm

from core.workload import spacecraft_workload

from adaptive_engine.optimizer_v2 import (
    RecoveryAwareOptimizer
)

from adaptive_engine.reliability import expected_loss


tasks = spacecraft_workload()
optimizer = RecoveryAwareOptimizer(tasks)
horizon = lcm(*(t.period for t in tasks))


def policy_loss(configuration, probabilities):

    return sum(
        expected_loss(
            probabilities[task.name],
            configuration[task.name]
        )
        * int(task.criticality)
        * (horizon // task.period)

        for task in tasks
    )


def main():

    scenarios = {
        f"UNIFORM_{p:.2f}": {
            task.name: p
            for task in tasks
        }

        for p in (
            0.00, 0.01, 0.05, 0.10,
            0.20, 0.30, 0.50, 0.70
        )
    }

    for target in tasks:

        scenarios[f"HOTSPOT_{target.name}"] = {
            task.name: (
                0.30 if task.name == target.name
                else 0.01
            )

            for task in tasks
        }

    fixed = optimizer.optimize({
        task.name: 0.05 for task in tasks
    })["configuration"]

    unique = set()

    for name, probabilities in scenarios.items():

        result = optimizer.optimize(probabilities)

        if result["status"] != "OPTIMAL":
            print(name, result["status"])
            continue

        configuration = result["configuration"]

        unique.add(tuple(configuration.values()))

        optimal_loss = policy_loss(
            configuration, probabilities
        )

        fixed_loss = policy_loss(
            fixed, probabilities
        )

        print("\nSCENARIO:", name)

        for task, mode in configuration.items():
            print(f"  {task}: {mode}")

        print("Reserved CPU:", result["cpu_percent"])
        print("Selected policy loss:", round(optimal_loss, 4))
        print("Fixed policy loss:", round(fixed_loss, 4))

        print(
            "Expected adaptation benefit:",
            round(fixed_loss - optimal_loss, 4)
        )

    print("\nUnique policies:", len(unique))
    print("Scenarios:", len(scenarios))


if __name__ == "__main__":
    main()
