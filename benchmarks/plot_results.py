from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


DATA = Path(
    "results/benchmarks/benchmark_summary.csv"
)

OUTPUT = Path(
    "results/benchmark_plots"
)

OUTPUT.mkdir(
    parents=True,
    exist_ok=True
)

summary = pd.read_csv(DATA)


def plot_metric(metric, ylabel, filename):

    selected = summary[
        summary["metric"] == metric
    ]

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    for architecture, group in selected.groupby(
        "architecture"
    ):

        group = group.sort_values(
            "fault_probability"
        )

        x = group["fault_probability"].to_numpy() * 100
        y = group["mean"].to_numpy()

        lower = group["ci95_lower"].to_numpy()
        upper = group["ci95_upper"].to_numpy()

        line, = ax.plot(
            x,
            y,
            marker="o",
            linewidth=2,
            label=architecture
        )

        ax.fill_between(
            x,
            lower,
            upper,
            alpha=0.12,
            color=line.get_color()
        )

    if metric == "mean_cpu_percent":

        ax.axhline(
            95,
            linestyle="--",
            label="CPU budget"
        )

    ax.set_xlabel(
        "Synthetic fault probability (%)"
    )

    ax.set_ylabel(ylabel)

    ax.set_title(
        f"AstraHeal: {ylabel}"
    )

    ax.grid(alpha=0.25)

    ax.legend(fontsize=8)

    fig.tight_layout()

    fig.savefig(
        OUTPUT / filename,
        dpi=300
    )

    plt.close(fig)


plots = [

    (
        "correctness_percent",
        "Computational correctness (%)",
        "01_correctness.png"
    ),

    (
        "sdc_percent",
        "Silent data corruption (%)",
        "02_silent_corruption.png"
    ),

    (
        "wrong_output_percent",
        "Incorrect output rate (%)",
        "03_wrong_outputs.png"
    ),

    (
        "computation_overhead_percent",
        "Computation overhead (%)",
        "04_computation_overhead.png"
    ),

    (
        "mean_cpu_percent",
        "Planned CPU utilization (%)",
        "05_cpu_utilization.png"
    ),

    (
        "mean_memory_bytes",
        "Modeled memory consumption (bytes)",
        "06_memory_consumption.png"
    ),

    (
        "mean_energy_units",
        "Modeled energy units",
        "07_energy_consumption.png"
    ),

    (
        "feasible_windows_percent",
        "Resource-feasible windows (%)",
        "08_resource_feasibility.png"
    )
]


for metric, ylabel, filename in plots:

    plot_metric(
        metric,
        ylabel,
        filename
    )

    print(f"Generated {filename}")


print("ALL BENCHMARK PLOTS GENERATED")
