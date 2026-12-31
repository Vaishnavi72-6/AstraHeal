from pathlib import Path

import numpy as np
import pandas as pd

from scipy.stats import t


METRICS = [
    "correctness_percent",
    "sdc_percent",
    "wrong_output_percent",
    "rejection_percent",
    "recovery_percent",
    "computation_overhead_percent",
    "mean_cpu_percent",
    "mean_memory_bytes",
    "mean_energy_units",
    "feasible_windows_percent"
]


def main():

    directory = Path("results/benchmarks")

    data = pd.read_csv(
        directory / "benchmark_raw.csv"
    )

    rows = []

    for (architecture, probability), group in data.groupby(
        ["architecture", "fault_probability"]
    ):

        for metric in METRICS:

            values = group[metric].dropna()

            n = len(values)

            mean = values.mean() if n else np.nan

            std = (
                values.std(ddof=1)
                if n > 1 else np.nan
            )

            margin = (
                t.ppf(0.975, n - 1)
                * std / np.sqrt(n)
                if n > 1 else np.nan
            )

            rows.append({

                "architecture": architecture,

                "fault_probability": probability,

                "metric": metric,

                "samples": n,

                "mean": mean,

                "std": std,

                "ci95_lower": mean - margin,

                "ci95_upper": mean + margin
            })

    summary = pd.DataFrame(rows)

    summary.to_csv(
        directory / "benchmark_summary.csv",
        index=False
    )

    correctness = summary[
        summary["metric"] == "correctness_percent"
    ]

    print("\n===== MEAN CORRECTNESS (%) =====")

    print(
        correctness.pivot(
            index="architecture",
            columns="fault_probability",
            values="mean"
        ).round(3).to_string()
    )

    feasibility = summary[
        summary["metric"] ==
        "feasible_windows_percent"
    ]

    print("\n===== RESOURCE FEASIBILITY (%) =====")

    print(
        feasibility.pivot(
            index="architecture",
            columns="fault_probability",
            values="mean"
        ).round(2).to_string()
    )

    print("\nStatistical analysis completed.")


if __name__ == "__main__":
    main()
