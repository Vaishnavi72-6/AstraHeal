from pathlib import Path

import pandas as pd
import numpy as np

from core.workload import spacecraft_workload

def main():

    path = Path("results/v2/hotspot_pilot.csv")
    df = pd.read_csv(path)

    architectures = [
        "V2_FIXED",
        "V2_ADAPTIVE",
        "V2_PROBE",
        "V2_POOLED"
    ]

    hotspots = {
        task.name
        for task in spacecraft_workload()
    }

    assert set(df["architecture"]) == set(architectures)
    assert set(df["hotspot"]) == hotspots

    keys = ["hotspot", "seed", "architecture"]

    assert not df.duplicated(keys).any()

    expected = (
        len(hotspots)
        * df["seed"].nunique()
        * len(architectures)
    )

    assert len(df) == expected
    assert df["windows"].nunique() == 1

    assert (
        df["feasible_windows_percent"] == 100
    ).all()

    assert (
        df["mean_reserved_cpu"] <= 95.000001
    ).all()

    paired = df.pivot(
        index=["hotspot", "seed"],
        columns="architecture",
        values="weighted_loss_per_job"
    )

    assert not paired.isna().any().any()

    rows = []

    for architecture in architectures[1:]:

        for hotspot in sorted(hotspots):

            group = paired.loc[hotspot]

            improvement = (
                group["V2_FIXED"]
                - group[architecture]
            )

            baseline = group["V2_FIXED"].mean()
            candidate = group[architecture].mean()

            rows.append({
                "hotspot": hotspot,
                "architecture": architecture,
                "fixed_loss": baseline,
                "candidate_loss": candidate,
                "loss_reduction_percent": (
                    100 * (baseline - candidate) / baseline
                    if baseline > 0 else np.nan
                ),
                "wins": int((improvement > 1e-9).sum()),
                "ties": int(
                    np.isclose(improvement, 0).sum()
                ),
                "losses": int(
                    (improvement < -1e-9).sum()
                )
            })

    summary = pd.DataFrame(rows)

    summary.to_csv(
        "results/v2/hotspot_analysis.csv",
        index=False
    )

    print("EXPERIMENT VALIDATION: PASSED")
    print("Experiments:", len(df))
    print("Simulated jobs:", df["jobs"].sum())

    print("\nPAIRED HOTSPOT COMPARISON:")
    print(summary.round(4).to_string(index=False))

    print("\nOVERALL ARCHITECTURE COMPARISON:")

    print(
        df.groupby("architecture")[
            [
                "correctness_percent",
                "wrong_output_percent",
                "weighted_loss_per_job",
                "tasks_observed",
                "mean_reserved_cpu"
            ]
        ].mean().round(4).to_string()
    )

    print("\nTOTAL WINS, TIES AND LOSSES:")

    print(
        summary.groupby("architecture")[
            ["wins", "ties", "losses"]
        ].sum().to_string()
    )

if __name__ == "__main__":
    main()
