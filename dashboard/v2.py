from pathlib import Path

import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

from scipy.stats import t

from core.workload import spacecraft_workload

from adaptive_engine.optimizer_v2 import (
    RecoveryAwareOptimizer
)


ROOT = Path(__file__).resolve().parents[1]


def render_v2():

    st.header("AstraHeal V2 — Research Lab")

    st.caption(
        "Observation-aware adaptive fault tolerance "
        "with bounded recovery and SMT optimization"
    )

    results_tab, optimizer_tab, embedded_tab = st.tabs([
        "Research Results",
        "V2 Optimizer",
        "Embedded Implementation"
    ])

    with results_tab:

        path = ROOT / "results/v2/confirmatory.csv"

        if not path.exists():

            st.warning("Confirmatory dataset unavailable.")

        else:

            df = pd.read_csv(path)

            paired = df.pivot(
                index=["seed", "hotspot"],
                columns="architecture",
                values="weighted_loss_per_job"
            )

            if not paired.isna().any().any():

                fixed = paired["V2_FIXED"].mean()
                adaptive = paired["V2_ADAPTIVE"].mean()

                reduction = 100 * (
                    fixed - adaptive
                ) / fixed

                improvement = (
                    paired["V2_FIXED"]
                    - paired["V2_ADAPTIVE"]
                )

                wins = (improvement > 1e-9).sum()

                cols = st.columns(4)

                cols[0].metric(
                    "Experiments", len(df)
                )

                cols[1].metric(
                    "Simulated Jobs",
                    f"{df['jobs'].sum():,}"
                )

                cols[2].metric(
                    "Weighted Loss Reduction",
                    f"{reduction:.2f}%"
                )

                cols[3].metric(
                    "Paired Wins",
                    f"{wins}/{len(paired)}"
                )

                summary = df.groupby(
                    "architecture",
                    as_index=False
                )[
                    "weighted_loss_per_job"
                ].mean()

                st.plotly_chart(
                    px.bar(
                        summary,
                        x="architecture",
                        y="weighted_loss_per_job",
                        color="architecture",
                        title="Mean Weighted Mission Loss",
                        labels={
                            "weighted_loss_per_job":
                            "Weighted Loss per Job"
                        }
                    ),
                    use_container_width=True
                )

                seed_effects = improvement.groupby(
                    level="seed"
                ).mean()

                n = len(seed_effects)

                if n > 1:

                    mean = seed_effects.mean()

                    margin = (
                        t.ppf(0.975, n - 1)
                        * seed_effects.std(ddof=1)
                        / np.sqrt(n)
                    )

                    st.write(
                        "Approximate 95% confidence "
                        "interval for the absolute paired "
                        f"improvement: [{mean-margin:.4f}, "
                        f"{mean+margin:.4f}]"
                    )

                comparison = df.groupby(
                    ["hotspot", "architecture"],
                    as_index=False
                )[
                    "weighted_loss_per_job"
                ].mean()

                st.plotly_chart(
                    px.bar(
                        comparison,
                        x="hotspot",
                        y="weighted_loss_per_job",
                        color="architecture",
                        barmode="group",
                        title="Fault Hotspot Comparison"
                    ),
                    use_container_width=True
                )

                st.dataframe(
                    df.groupby("architecture")[
                        [
                            "correctness_percent",
                            "wrong_output_percent",
                            "weighted_loss_per_job",
                            "mean_reserved_cpu",
                            "feasible_windows_percent"
                        ]
                    ].mean().round(4),
                    use_container_width=True
                )

                st.download_button(
                    "Download Confirmatory Dataset",
                    path.read_bytes(),
                    file_name="astraheal_v2_results.csv",
                    mime="text/csv"
                )

        st.info(
            "Results concern synthetic fault conditions "
            "and modelled resource costs, not physical "
            "spacecraft measurements."
        )

    with optimizer_tab:

        tasks = spacecraft_workload()

        st.subheader("Recovery-Aware Protection Allocation")

        with st.form("v2_optimizer_form"):

            cpu = st.slider(
                "CPU reservation budget (%)",
                65, 100, 95
            )

            memory = st.slider(
                "Protection memory budget (bytes)",
                0, 4096, 2048, step=256
            )

            mandatory = st.checkbox(
                "Require protection for all critical tasks"
            )

            st.markdown("#### Estimated Fault Probabilities")

            probabilities = {}

            for task in tasks:

                probabilities[task.name] = st.slider(
                    task.name,
                    0, 100, 5,
                    key=f"v2_{task.name}"
                ) / 100

            submitted = st.form_submit_button(
                "Optimize Protection",
                type="primary"
            )

        if submitted:

            protected = {
                task.name
                for task in tasks
                if mandatory
                and int(task.criticality) == 4
            }

            optimizer = RecoveryAwareOptimizer(
                tasks,
                cpu_budget=cpu,
                memory_budget=memory,
                minimum_protected=protected
            )

            with st.spinner("Solving resource constraints..."):

                result = optimizer.optimize(probabilities)

            if result["status"] == "OPTIMAL":

                cols = st.columns(3)

                cols[0].metric(
                    "Reserved CPU",
                    f"{result['cpu_percent']:.1f}%"
                )

                cols[1].metric(
                    "Protection Memory",
                    f"{result['memory_bytes']} B"
                )

                cols[2].metric(
                    "Modelled Deadline Misses",
                    result["deadline_misses"]
                )

                st.dataframe(
                    pd.DataFrame([
                        {
                            "Mission Task": name,
                            "Estimated Risk (%)":
                                probabilities[name] * 100,
                            "Protection": mode
                        }
                        for name, mode in
                        result["configuration"].items()
                    ]),
                    hide_index=True,
                    use_container_width=True
                )

            else:

                st.warning(
                    f"Optimization status: {result['status']}"
                )

        st.caption(
            "This laboratory accepts user-supplied "
            "probability estimates. The research simulator "
            "uses Bayesian fault observations."
        )

    with embedded_tab:

        st.subheader("ARM Cortex-M4 Embedded Selector")

        cols = st.columns(3)

        cols[0].metric("Object Footprint", "2,682 B")
        cols[1].metric("Static Data", "0 B")
        cols[2].metric("Onboard SMT Solver", "None")

        st.markdown("""
        - Offline feasible configuration generation
        - Integer-only runtime protection selection
        - Bounded configuration search
        - Optional mandatory critical-task protection
        - Native C and ARM cross-compilation
        """)

        log = ROOT / "results/v2/embedded_cross_validation.txt"

        if log.exists():

            with st.expander("Python-C Cross-Validation Log"):
                st.code(log.read_text())

        st.warning(
            "Object size excludes stack and complete firmware. "
            "Physical hardware validation remains future work."
        )
