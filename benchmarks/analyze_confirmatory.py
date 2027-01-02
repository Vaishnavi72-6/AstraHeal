import pandas as pd
import numpy as np

from scipy.stats import t


df = pd.read_csv("results/v2/confirmatory.csv")

assert len(df) == 120
assert set(df["seed"]) == set(range(100, 110))
assert df["hotspot"].nunique() == 6
assert set(df["architecture"]) == {
    "V2_FIXED", "V2_ADAPTIVE"
}

assert not df.duplicated(
    ["seed", "hotspot", "architecture"]
).any()

assert (df["windows"] == 10).all()
assert (df["feasible_windows_percent"] == 100).all()
assert (df["mean_reserved_cpu"] <= 95.000001).all()

paired = df.pivot(
    index=["seed", "hotspot"],
    columns="architecture",
    values="weighted_loss_per_job"
)

assert not paired.isna().any().any()

paired["improvement"] = (
    paired["V2_FIXED"] - paired["V2_ADAPTIVE"]
)

# Aggregate across hotspots before calculating
# uncertainty across independent random seeds.
seed_effects = paired["improvement"].groupby(
    level="seed"
).mean()

n = len(seed_effects)
mean = seed_effects.mean()

sem = seed_effects.std(ddof=1) / np.sqrt(n)

margin = t.ppf(0.975, n - 1) * sem

baseline = paired["V2_FIXED"].mean()
adaptive = paired["V2_ADAPTIVE"].mean()

print("CONFIRMATORY EXPERIMENT VALIDATION: PASSED")
print("Experiments:", len(df))
print("Simulated jobs:", df["jobs"].sum())

print("\nPRIMARY OUTCOME")
print("Fixed mean loss:", round(baseline, 6))
print("Adaptive mean loss:", round(adaptive, 6))

print(
    "Relative loss reduction (%):",
    round(100 * (baseline - adaptive) / baseline, 4)
)

print("Mean paired improvement:", round(mean, 6))

print(
    "Approximate 95% confidence interval:",
    (round(mean - margin, 6), round(mean + margin, 6))
)

print("\nWIN/TIE/LOSS")
print("Wins:", (paired["improvement"] > 1e-9).sum())
print("Ties:", np.isclose(paired["improvement"], 0).sum())
print("Losses:", (paired["improvement"] < -1e-9).sum())

print("\nHOTSPOT COMPARISON")

print(
    paired.groupby("hotspot").mean().round(5)
)

print("\nSECONDARY METRICS")

print(
    df.groupby("architecture")[
        [
            "correctness_percent",
            "wrong_output_percent",
            "weighted_loss_per_job",
            "mean_reserved_cpu",
            "feasible_windows_percent"
        ]
    ].mean().round(5)
)
