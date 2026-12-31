import csv
import json

from pathlib import Path
from dataclasses import asdict
from collections import Counter

from core.workload import spacecraft_workload
from core.protected_execution import ProtectedExecutor

from adaptive_engine.risk import RiskEstimator
from adaptive_engine.optimizer import (
    AdaptiveOptimizer,
    ResourceBudget
)


tasks = spacecraft_workload()

optimizer = AdaptiveOptimizer(
    tasks,
    ResourceBudget(
        cpu_percent=95,
        memory_bytes=2048,
        energy_units=100
    )
)

executor = ProtectedExecutor(seed=42)

risk = RiskEstimator(alpha=0.3)

windows = [0.01] * 4 + [0.25] * 4 + [0.05] * 4

records = []
telemetry = []

print("===== ASTRAHEAL INTEGRATED MISSION =====")

for window, probability in enumerate(windows, 1):

    weights = {
        task.name: risk.weight(task.name)
        for task in tasks
    }

    plan = optimizer.optimize(weights)

    if plan["status"] != "OPTIMAL":
        print("No feasible protection configuration")
        break

    observations = Counter()
    window_records = []

    print(f"\n--- WINDOW {window} ---")
    print("Fault probability:", probability)
    print("Planned CPU:", plan["cpu_percent"], "%")

    for task in tasks:

        mode = plan["configuration"][task.name]

        releases = (
            optimizer.horizon // task.period
        )

        for job in range(releases):

            cycle = (
                (window - 1) * optimizer.horizon
                + job * task.period
            )

            result = executor.execute(
                task.name,
                cycle,
                mode,
                probability
            )

            record = asdict(result)

            record["window"] = window
            record["fault_probability"] = probability

            records.append(record)
            window_records.append(record)

            if result.detected:
                observations[task.name] += 1

        risk.update(
            task.name,
            observations[task.name]
        )

        print(f"{task.name:<22}: {mode}")

    total = len(window_records)

    correct = sum(
        r["correct"] for r in window_records
    )

    silent = sum(
        r["silent_corruption"]
        for r in window_records
    )

    entry = {
        "window": window,
        "fault_probability": probability,
        "jobs": total,
        "correct_jobs": correct,
        "correctness_percent":
            100 * correct / total,
        "silent_corruptions": silent,
        "detected_jobs": sum(
            r["detected"]
            for r in window_records
        ),
        "recovered_jobs": sum(
            r["recovered"]
            for r in window_records
        ),
        "planned_cpu_percent":
            plan["cpu_percent"],
        "planned_deadline_misses":
            plan["deadline_misses"],
        "actual_computation_count": sum(
            r["executions"]
            for r in window_records
        ),
        "configuration": plan["configuration"],
        "risk": risk.summary()
    }

    telemetry.append(entry)

    print(
        f"Correct jobs: {correct}/{total}"
    )

    print("Silent corruptions:", silent)


Path("results").mkdir(exist_ok=True)

if records:
    with open(
        "results/mission_jobs.csv", "w"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(records[0])
        )

        writer.writeheader()
        writer.writerows(records)


with open(
    "results/mission_telemetry.json", "w"
) as file:
    json.dump(telemetry, file, indent=4)


print("\n===== FINAL MISSION SUMMARY =====")

print("Total jobs:", len(records))

print(
    "Correct jobs:",
    sum(r["correct"] for r in records)
)

print(
    "Detected faulty jobs:",
    sum(r["detected"] for r in records)
)

print(
    "Successfully recovered jobs:",
    sum(r["recovered"] for r in records)
)

print(
    "Silent corruptions:",
    sum(r["silent_corruption"] for r in records)
)

print(
    "Injected replica faults:",
    sum(r["injected_faults"] for r in records)
)

print("\nMission datasets saved.")
