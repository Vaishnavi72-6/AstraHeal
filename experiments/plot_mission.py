import json
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from pathlib import Path


with open("results/mission_telemetry.json") as file:
    data = json.load(file)

windows = [r["window"] for r in data]

Path("results/plots").mkdir(
    parents=True,
    exist_ok=True
)

metrics = [
    (
        "correctness_percent",
        "Mission Correctness (%)",
        "mission_correctness"
    ),
    (
        "silent_corruptions",
        "Silent Data Corruptions",
        "silent_corruptions"
    ),
    (
        "recovered_jobs",
        "Successfully Recovered Jobs",
        "recovered_jobs"
    ),
    (
        "planned_cpu_percent",
        "Planned CPU Utilization (%)",
        "cpu_utilization"
    )
]

for key, label, filename in metrics:

    plt.figure(figsize=(10, 5))

    plt.plot(
        windows,
        [r[key] for r in data],
        marker="o",
        linewidth=2
    )

    plt.axvspan(
        4.5, 8.5,
        alpha=0.15,
        label="Simulated radiation storm"
    )

    plt.title("AstraHeal - " + label)
    plt.xlabel("Monitoring Window")
    plt.ylabel(label)
    plt.xticks(windows)
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        f"results/plots/{filename}.png",
        dpi=300
    )

    plt.close()

print("All mission graphs generated.")
