import json
from pathlib import Path

from core.workload import spacecraft_workload

from adaptive_engine.risk import RiskEstimator

from adaptive_engine.optimizer import (
    AdaptiveOptimizer,
    ResourceBudget
)


tasks = spacecraft_workload()

budget = ResourceBudget(
    cpu_percent=95,
    memory_bytes=2048,
    energy_units=100
)

optimizer = AdaptiveOptimizer(tasks, budget)

risk = RiskEstimator(alpha=0.3)

results = {}

scenarios = {
    "NORMAL": {},

    "ATTITUDE_FAULT_BURST": {
        "Attitude Control": 15
    },

    "POWER_FAULT_BURST": {
        "Power Management": 15
    },

    "PAYLOAD_FAULT_BURST": {
        "Payload Processing": 15
    },

    "RADIATION_STORM": {
        task.name: 15
        for task in tasks
    }
}

print("===== ASTRAHEAL ADAPTIVE OPTIMIZER =====")

for scenario, observations in scenarios.items():

    # Independent scenario comparison.
    risk = RiskEstimator(alpha=0.3)

    for task in tasks:
        risk.update(
            task.name,
            observations.get(task.name, 0)
        )

    weights = {
        task.name: risk.weight(task.name)
        for task in tasks
    }

    result = optimizer.optimize(weights)

    results[scenario] = {
        "risk": risk.summary(),
        "optimization": result
    }

    print(f"\n===== {scenario} =====")
    print("Status:", result["status"])

    if result["status"] != "OPTIMAL":
        continue

    for name, mode in result[
        "configuration"
    ].items():
        print(f"{name:<22}: {mode}")

    print(
        f"CPU demand: "
        f"{result['cpu_percent']:.2f}%"
    )

    print(
        "Memory overhead:",
        result["memory_bytes"],
        "bytes"
    )

    print(
        "Energy cost:",
        result["energy_units"]
    )

    print("Protection utility:", result["utility"])

    print(
        "Deadline misses:",
        result["deadline_misses"]
    )

    print(
        "Rejected configurations:",
        result["rejected_configurations"]
    )


Path("results").mkdir(exist_ok=True)

with open(
    "results/adaptive_optimization.json", "w"
) as file:
    json.dump(results, file, indent=4)

print("\nOptimization results saved successfully")
