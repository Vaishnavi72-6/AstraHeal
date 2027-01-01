import argparse
from pathlib import Path
from functools import lru_cache
from collections import Counter
from math import lcm

import pandas as pd

from core.workload import spacecraft_workload

from adaptive_engine.optimizer import (
    AdaptiveOptimizer,
    ResourceBudget
)

from adaptive_engine.risk import RiskEstimator
from adaptive_engine.observation_risk import (
    ObservationRiskEstimator
)

from benchmarks.baselines import (
    ARCHITECTURES,
    baseline_configuration
)

from benchmarks.execution import execute_job
from benchmarks.resources import evaluate_resources


TASKS = spacecraft_workload()

HORIZON = lcm(
    *(task.period for task in TASKS)
)

PROBABILITIES = [
    0.00, 0.01, 0.05, 0.10,
    0.20, 0.30, 0.50
]

OPTIMIZER = AdaptiveOptimizer(
    TASKS,
    ResourceBudget(
        cpu_percent=95,
        memory_bytes=2048,
        energy_units=100
    )
)


@lru_cache(maxsize=None)
def optimize_configuration(weights):

    risk_weights = dict(zip(
        [task.name for task in TASKS],
        weights
    ))

    result = OPTIMIZER.optimize(risk_weights)

    if result["status"] != "OPTIMAL":

        raise RuntimeError(
            f"Optimizer failed: {result}"
        )

    return result["configuration"]


@lru_cache(maxsize=None)
def cached_resources(modes):

    configuration = dict(zip(
        [task.name for task in TASKS],
        modes
    ))

    return evaluate_resources(
        TASKS, configuration
    )


def run_experiment(
    architecture,
    probability,
    seed,
    windows,
    risk_model="v1"
):

    if risk_model == "v1":
        risk = RiskEstimator(alpha=0.3)
    elif risk_model == "v2":
        risk = ObservationRiskEstimator()
    else:
        raise ValueError("Unknown risk model")

    totals = Counter()

    cpu_values = []
    memory_values = []
    energy_values = []

    feasible_windows = 0
    deadline_misses = 0
    unknown_deadline_windows = 0

    protection_counts = Counter()

    for window in range(windows):

        if architecture == "ASTRAHEAL":

            weights = tuple(
                risk.weight(task.name)
                for task in TASKS
            )

            configuration = optimize_configuration(
                weights
            )

        else:

            configuration = baseline_configuration(
                architecture, TASKS
            )

        modes = tuple(
            configuration[task.name]
            for task in TASKS
        )

        resources = cached_resources(modes)

        cpu_values.append(
            resources["cpu_percent"]
        )

        memory_values.append(
            resources["memory_bytes"]
        )

        energy_values.append(
            resources["energy_units"]
        )

        feasible_windows += int(
            resources["feasible"]
        )

        misses = resources["deadline_misses"]

        if misses is None:

            unknown_deadline_windows += 1

        else:

            deadline_misses += misses

        for task in TASKS:

            mode = configuration[task.name]

            releases = HORIZON // task.period

            detected_jobs = 0

            for job in range(releases):

                cycle = (
                    window * HORIZON
                    + job * task.period
                )

                result = execute_job(
                    task.name,
                    cycle,
                    mode,
                    probability,
                    seed
                )

                totals["jobs"] += 1
                totals["correct"] += result.correct
                totals["detected"] += result.detected
                totals["recovered"] += result.recovered

                totals["silent"] += (
                    result.silent_corruption
                )

                totals["wrong"] += result.wrong_output
                totals["rejected"] += result.rejected

                totals["executions"] += result.executions

                totals["injected"] += (
                    result.injected_faults
                )

                detected_jobs += result.detected

                protection_counts[mode] += 1

            # Normalize observations by task releases.
            if risk_model == "v1":
                risk.update(
                    task.name,
                    10 * detected_jobs / releases
                )

            elif mode in ("NONE", "DMR", "TMR"):
                risk.update(
                    task.name,
                    mode,
                    releases,
                    detected_jobs
                )

            # Checkpoint observations are excluded
            # until a realistic detection model exists.

    jobs = totals["jobs"]

    return {

        "architecture": architecture,
        "fault_probability": probability,
        "seed": seed,
        "windows": windows,

        "jobs": jobs,

        "correct_jobs": totals["correct"],

        "correctness_percent":
            100 * totals["correct"] / jobs,

        "sdc_percent":
            100 * totals["silent"] / jobs,

        "wrong_output_percent":
            100 * totals["wrong"] / jobs,

        "rejection_percent":
            100 * totals["rejected"] / jobs,

        "detected_jobs": totals["detected"],

        "recovered_jobs": totals["recovered"],

        "recovery_percent":
            100 * totals["recovered"] /
            totals["detected"]
            if totals["detected"] else None,

        "computation_overhead_percent":
            100 * (
                totals["executions"] - jobs
            ) / jobs,

        "mean_cpu_percent":
            sum(cpu_values) / windows,

        "mean_memory_bytes":
            sum(memory_values) / windows,

        "mean_energy_units":
            sum(energy_values) / windows,

        "feasible_windows_percent":
            100 * feasible_windows / windows,

        "planned_deadline_misses":
            deadline_misses
            if not unknown_deadline_windows
            else None,

        "injected_faults": totals["injected"],

        "none_jobs": protection_counts["NONE"],

        "checkpoint_jobs":
            protection_counts["CHECKPOINT"],

        "dmr_jobs": protection_counts["DMR"],

        "tmr_jobs": protection_counts["TMR"]
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--seeds", type=int, default=30
    )

    parser.add_argument(
        "--windows", type=int, default=10
    )

    args = parser.parse_args()

    if args.seeds < 1 or args.windows < 1:
        parser.error("Seeds and windows must be positive")

    rows = []

    total = (
        len(ARCHITECTURES)
        * len(PROBABILITIES)
        * args.seeds
    )

    output = Path("results/benchmarks")

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    for probability in PROBABILITIES:

        for seed in range(args.seeds):

            for architecture in ARCHITECTURES:

                result = run_experiment(
                    architecture,
                    probability,
                    seed,
                    args.windows
                )

                rows.append(result)

                print(
                    f"[{len(rows)}/{total}] "
                    f"{architecture:20s} "
                    f"p={probability:.2f} "
                    f"seed={seed:02d} "
                    f"correctness="
                    f"{result['correctness_percent']:.2f}%",
                    flush=True
                )

        # Save completed probability groups.
        pd.DataFrame(rows).to_csv(
            output / "benchmark_raw.csv",
            index=False
        )

    print("\nBENCHMARK CAMPAIGN COMPLETE")

    print(f"Experiments: {len(rows)}")

    print(
        f"Total jobs: "
        f"{sum(row['jobs'] for row in rows):,}"
    )


if __name__ == "__main__":
    main()
