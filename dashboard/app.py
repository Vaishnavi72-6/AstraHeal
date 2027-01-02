import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st
import plotly.express as px

from core.processor import Processor
from core.memory import Memory
from core.workload import spacecraft_workload

from fault_detection.monitor import FaultMonitor
from recovery.checkpoint import CheckpointManager
from recovery.engine import RecoveryEngine

from adaptive_engine.optimizer import (
    AdaptiveOptimizer,
    ResourceBudget
)

from adaptive_engine.risk import RiskEstimator
from formal_verification.proofs import run_all

from benchmarks.execution import execute_job


st.set_page_config(
    page_title="AstraHeal Mission Control",
    page_icon="🛰️",
    layout="wide"
)

RESULTS = ROOT / "results"

TASKS = spacecraft_workload()

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
}
[data-testid="stMetric"] {
    background-color: #142033;
    border: 1px solid #26364A;
    padding: 18px;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("🛰️ ASTRAHEAL")

st.caption(
    "Autonomous Self-Healing Spacecraft "
    "Computing Architecture"
)

page = st.sidebar.radio(
    "MISSION CONTROL",
    [
        "Mission Overview",
        "Fault Injection Laboratory",
        "Recovery Laboratory",
        "Adaptive Optimizer",
        "Mission Telemetry",
        "Research Benchmarking",
        "Formal Verification",
        "V2 Research Lab"
    ]
)

st.sidebar.divider()

st.sidebar.caption(
    "Radiation-inspired fault simulation | "
    "Embedded systems research prototype"
)


def load_json(filename):

    path = RESULTS / filename

    if not path.exists():
        return None

    with open(path) as file:
        return json.load(file)


def load_csv(filename):

    path = RESULTS / filename

    if not path.exists():
        return None

    return pd.read_csv(path)


def metric_row(values):

    columns = st.columns(len(values))

    for column, (label, value) in zip(
        columns, values
    ):
        column.metric(label, value)


# ==========================================
# MISSION OVERVIEW
# ==========================================

if page == "Mission Overview":

    st.header("Spacecraft Computing Overview")

    metric_row([
        ("Mission Tasks", len(TASKS)),
        ("CPU Budget", "95%"),
        ("Protection Memory Budget", "2048 B"),
        ("Protection Modes", 4)
    ])

    st.subheader("Mission Subsystems")

    rows = []

    for task in TASKS:

        rows.append({
            "Subsystem": task.name,
            "Criticality": task.criticality.name,
            "Period (ms)": task.period,
            "Execution (ms)": task.execution_time,
            "Deadline (ms)": task.deadline,
            "Utilization (%)":
                100 * task.utilization
        })

    frame = pd.DataFrame(rows)

    st.dataframe(
        frame,
        use_container_width=True,
        hide_index=True
    )

    fig = px.bar(
        frame,
        x="Subsystem",
        y="Utilization (%)",
        color="Criticality",
        title="Nominal Mission CPU Distribution"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.subheader("Architecture Capabilities")

    st.markdown("""
    - Virtual 32-bit spacecraft processor
    - SECDED-protected memory
    - Radiation-inspired fault injection
    - CRC, watchdog, DMR and TMR detection
    - Selective checkpoint recovery
    - Z3-based adaptive resource optimization
    - Native C fault-tolerance middleware
    - FreeRTOS mission execution
    - ARM Cortex-M4 cross-compilation
    """)

    st.info(
        "This dashboard operates on simulated "
        "mission data, not live satellite telemetry."
    )


# ==========================================
# FAULT INJECTION LABORATORY
# ==========================================

elif page == "Fault Injection Laboratory":

    st.header("Radiation-Inspired Fault Laboratory")

    fault_type = st.selectbox(
        "Fault type",
        [
            "Single Event Upset (SEU)",
            "Multiple Bit Upset (MBU)",
            "Processor Register Upset"
        ]
    )

    value = st.number_input(
        "Original unsigned 32-bit value",
        min_value=0,
        max_value=4294967295,
        value=123456,
        step=1
    )

    max_bit = (
        31 if fault_type ==
        "Processor Register Upset"
        else 38
    )

    bit = st.slider(
        "Fault bit position",
        0, max_bit, 5
    )

    second_bit = None

    if fault_type == "Multiple Bit Upset (MBU)":

        second_bit = st.slider(
            "Second fault bit position",
            0, 38, 10
        )

    if st.button(
        "Inject Fault",
        type="primary"
    ):

        if second_bit == bit:

            st.error(
                "Select two distinct bit positions."
            )

            st.stop()

        monitor = FaultMonitor()

        if fault_type == "Processor Register Upset":

            processor = Processor()

            processor.write_register(
                0, int(value)
            )

            monitor.crc.protect_state(
                "CPU_STATE",
                processor.snapshot()
            )

            processor.inject_bit_flip(0, bit)

            corrupted = processor.read_register(0)

            valid = monitor.check_integrity(
                "CPU_STATE",
                processor.snapshot(),
                10
            )

            metric_row([
                ("Original", value),
                ("Corrupted", corrupted),
                ("Integrity", "VALID" if valid else "FAILED")
            ])

            if not valid:
                st.warning(
                    "Register corruption detected by CRC."
                )

        else:

            memory = Memory()

            memory.write(0, int(value))

            memory.inject_bit_flip(0, bit)

            if second_bit is not None:
                memory.inject_bit_flip(
                    0, second_bit
                )

            output = monitor.read_memory(
                memory, 0, 10
            )

            metric_row([
                ("Original", value),
                (
                    "Recovered",
                    output if output is not None
                    else "REJECTED"
                ),
                (
                    "ECC Corrections",
                    memory.stats["corrected"]
                )
            ])

            if output is None:

                st.error(
                    "Uncorrectable memory fault detected."
                )

            elif output == value:

                st.success(
                    "Original data recovered. "
                    "Memory scrubbing completed."
                )

            else:

                st.error(
                    "Incorrect data returned."
                )

            st.json(memory.get_statistics())

        st.subheader("Fault Detection Reports")

        st.json(monitor.export())


# ==========================================
# RECOVERY LABORATORY
# ==========================================

elif page == "Recovery Laboratory":

    st.header("Autonomous Selective Recovery")

    bit = st.slider(
        "Register fault position",
        0, 31, 5
    )

    corrupt_checkpoint = st.checkbox(
        "Corrupt the latest checkpoint"
    )

    destroy_all = st.checkbox(
        "Corrupt every checkpoint"
    )

    if st.button(
        "Execute Recovery Scenario",
        type="primary"
    ):

        cpu = Processor()
        monitor = FaultMonitor()

        checkpoints = CheckpointManager(
            max_versions=3
        )

        recovery = RecoveryEngine(
            checkpoints,
            max_retries=2
        )

        cpu.write_register(0, 150)

        recovery.register_component(
            "CPU_STATE",
            cpu.snapshot,
            cpu.restore
        )

        recovery.checkpoint("CPU_STATE", 0)
        recovery.checkpoint("CPU_STATE", 5)

        monitor.crc.protect_state(
            "CPU_STATE",
            cpu.snapshot()
        )

        if corrupt_checkpoint:

            checkpoints.history[
                "CPU_STATE"
            ][-1].payload = b"CORRUPTED"

        if destroy_all:

            for checkpoint in checkpoints.history[
                "CPU_STATE"
            ]:

                checkpoint.payload = b"CORRUPTED"

        cpu.inject_bit_flip(0, bit)

        corrupted = cpu.read_register(0)

        monitor.check_integrity(
            "CPU_STATE",
            cpu.snapshot(),
            10
        )

        record = recovery.recover(
            monitor.reports[-1]
        )

        restored = cpu.read_register(0)

        metric_row([
            ("Original", 150),
            ("Corrupted", corrupted),
            ("Final Register", restored),
            ("System Mode", recovery.mode.value)
        ])

        if record.success:

            st.success(
                "Selective recovery completed."
            )

        else:

            st.error(
                "Recovery failed. SAFE MODE activated."
            )

        st.subheader("Recovery Summary")

        st.json(recovery.summary())

        st.subheader("Recovery Audit Trail")

        st.json(recovery.export())


# ==========================================
# ADAPTIVE OPTIMIZER
# ==========================================

elif page == "Adaptive Optimizer":

    st.header("Z3 Adaptive Protection Optimizer")

    col1, col2, col3 = st.columns(3)

    cpu_budget = col1.slider(
        "CPU budget (%)",
        50, 100, 95
    )

    memory_budget = col2.slider(
        "Protection memory (bytes)",
        0, 8192, 2048,
        step=256
    )

    energy_budget = col3.slider(
        "Modeled energy budget",
        50, 300, 100
    )

    st.subheader("Observed Fault Intensity")

    estimator = RiskEstimator(alpha=0.3)

    for task in TASKS:

        observed = st.slider(
            task.name,
            0, 30, 0,
            key=task.name
        )

        estimator.update(
            task.name,
            observed
        )

    if st.button(
        "Optimize Protection",
        type="primary"
    ):

        optimizer = AdaptiveOptimizer(
            TASKS,
            ResourceBudget(
                cpu_percent=cpu_budget,
                memory_bytes=memory_budget,
                energy_units=energy_budget
            )
        )

        weights = {
            task.name:
                estimator.weight(task.name)
            for task in TASKS
        }

        with st.spinner(
            "Solving resource constraints..."
        ):

            result = optimizer.optimize(
                weights
            )

        if result["status"] != "OPTIMAL":

            st.error(
                f"Optimization status: "
                f"{result['status']}"
            )

            st.json(result)

        else:

            st.success(
                "Optimal modeled protection "
                "configuration found."
            )

            metric_row([
                (
                    "Planned CPU",
                    f"{result['cpu_percent']:.1f}%"
                ),
                (
                    "Protection Memory",
                    f"{result['memory_bytes']} B"
                ),
                (
                    "Modeled Energy",
                    result["energy_units"]
                ),
                (
                    "Planned Deadline Misses",
                    result["deadline_misses"]
                )
            ])

            configuration = pd.DataFrame([
                {
                    "Subsystem": task,
                    "Protection": mode,
                    "Risk Weight": weights[task]
                }

                for task, mode
                in result["configuration"].items()
            ])

            st.dataframe(
                configuration,
                use_container_width=True,
                hide_index=True
            )

            fig = px.bar(
                configuration,
                x="Subsystem",
                y="Risk Weight",
                color="Protection",
                title="Adaptive Protection Allocation"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.json(result)


# ==========================================
# MISSION TELEMETRY
# ==========================================

elif page == "Mission Telemetry":

    st.header("Mission Simulation Telemetry")

    telemetry = load_json(
        "mission_telemetry.json"
    )

    if not telemetry:

        st.warning(
            "Mission telemetry unavailable. Run:"
        )

        st.code(
            "python -m experiments.integrated_mission"
        )

    else:

        data = pd.DataFrame(telemetry)

        total_jobs = data["jobs"].sum()

        correct = data["correct_jobs"].sum()

        metric_row([
            ("Simulated Jobs", int(total_jobs)),
            (
                "Correctness",
                f"{100 * correct / total_jobs:.2f}%"
            ),
            (
                "Silent Corruptions",
                int(data["silent_corruptions"].sum())
            ),
            (
                "Recovered Jobs",
                int(data["recovered_jobs"].sum())
            )
        ])

        metrics = [
            "correctness_percent",
            "silent_corruptions",
            "recovered_jobs",
            "planned_cpu_percent",
            "actual_computation_count"
        ]

        for metric in metrics:

            fig = px.line(
                data,
                x="window",
                y=metric,
                markers=True,
                title=metric.replace(
                    "_", " "
                ).title()
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        st.subheader("Window-Level Telemetry")

        st.dataframe(
            data,
            use_container_width=True
        )

    st.divider()

    st.subheader("Embedded FreeRTOS Mission Log")

    log = RESULTS / "embedded_mission.log"

    if log.exists():

        st.code(
            log.read_text()[-20000:],
            language="text"
        )

    else:

        st.caption(
            "Embedded mission log not available."
        )


# ==========================================
# RESEARCH BENCHMARKING
# ==========================================

elif page == "Research Benchmarking":

    st.header("Comparative Architecture Evaluation")

    raw = load_csv(
        "benchmarks/benchmark_raw.csv"
    )

    summary = load_csv(
        "benchmarks/benchmark_summary.csv"
    )

    if raw is None or summary is None:

        st.warning(
            "Benchmark results are unavailable."
        )

        st.code(
            "python -m benchmarks.run_benchmark "
            "--seeds 30 --windows 10\n"
            "python -m benchmarks.analyze"
        )

    else:

        metric_row([
            (
                "Architectures",
                raw["architecture"].nunique()
            ),
            (
                "Experiments",
                len(raw)
            ),
            (
                "Simulated Jobs",
                f"{raw['jobs'].sum():,}"
            ),
            (
                "Random Seeds",
                raw["seed"].nunique()
            )
        ])

        architectures = st.multiselect(
            "Compare architectures",
            sorted(
                summary["architecture"].unique()
            ),
            default=sorted(
                summary["architecture"].unique()
            )
        )

        metric = st.selectbox(
            "Evaluation metric",
            sorted(
                summary["metric"].unique()
            )
        )

        selected = summary[
            (summary["metric"] == metric)
            & (
                summary["architecture"].isin(
                    architectures
                )
            )
        ].copy()

        selected["Fault Probability (%)"] = (
            selected["fault_probability"] * 100
        )

        selected["Upper Error"] = (
            selected["ci95_upper"]
            - selected["mean"]
        ).clip(lower=0)

        selected["Lower Error"] = (
            selected["mean"]
            - selected["ci95_lower"]
        ).clip(lower=0)

        fig = px.line(
            selected,
            x="Fault Probability (%)",
            y="mean",
            color="architecture",
            markers=True,
            error_y="Upper Error",
            error_y_minus="Lower Error",
            title=metric.replace(
                "_", " "
            ).title()
        )

        if metric == "mean_cpu_percent":

            fig.add_hline(
                y=95,
                line_dash="dash",
                annotation_text="CPU budget"
            )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            selected,
            use_container_width=True
        )

        st.download_button(
            "Download Benchmark Dataset",
            raw.to_csv(index=False),
            file_name="astraheal_benchmark.csv",
            mime="text/csv"
        )

        st.caption(
            "Confidence intervals are calculated "
            "across random seeds. Resource estimates "
            "are modeled, not measured hardware costs."
        )

    st.divider()

    st.subheader("Interactive Protection Experiment")

    task = st.selectbox(
        "Mission task",
        [task.name for task in TASKS]
    )

    probability = st.slider(
        "Synthetic fault probability",
        0.0, 1.0, 0.1
    )

    trials = st.slider(
        "Jobs per protection mode",
        100, 2000, 500,
        step=100
    )

    if st.button("Run Comparison"):

        rows = []

        for mode in [
            "NONE", "CHECKPOINT", "DMR", "TMR"
        ]:

            results = [
                execute_job(
                    task,
                    cycle,
                    mode,
                    probability,
                    42
                )

                for cycle in range(trials)
            ]

            rows.append({

                "Protection": mode,

                "Correctness (%)":
                    100 * sum(
                        r.correct for r in results
                    ) / trials,

                "Silent Corruption (%)":
                    100 * sum(
                        r.silent_corruption
                        for r in results
                    ) / trials,

                "Computation Overhead (%)":
                    100 * (
                        sum(
                            r.executions
                            for r in results
                        ) - trials
                    ) / trials
            })

        comparison = pd.DataFrame(rows)

        st.dataframe(
            comparison,
            hide_index=True,
            use_container_width=True
        )

        st.plotly_chart(
            px.bar(
                comparison,
                x="Protection",
                y="Correctness (%)",
                color="Protection"
            ),
            use_container_width=True
        )


# ==========================================
# FORMAL VERIFICATION
# ==========================================

elif page == "Formal Verification":

    st.header("Z3 Formal Property Verification")

    st.write(
        "Check whether violations of the "
        "modeled safety properties are satisfiable."
    )

    if st.button(
        "Execute Formal Verification",
        type="primary"
    ):

        with st.spinner(
            "Running Z3 proof obligations..."
        ):

            proofs = run_all()

        verified = sum(
            proof["verified"]
            for proof in proofs
        )

        metric_row([
            ("Properties", len(proofs)),
            ("Verified Models", verified),
            ("Other Results", len(proofs) - verified)
        ])

        for proof in proofs:

            if proof["verified"]:

                st.success(
                    f"{proof['property']} — UNSAT"
                )

            else:

                st.warning(
                    f"{proof['property']} — "
                    f"{proof['status']}"
                )

                st.write(
                    proof.get("counterexample")
                )

        st.info(
            "UNSAT means no violation exists "
            "under the encoded assumptions. "
            "These are abstract model checks, "
            "not complete implementation proofs."
        )


elif page == "V2 Research Lab":

    from dashboard.v2 import render_v2

    render_v2()


st.sidebar.divider()

st.sidebar.caption(
    "AstraHeal | Spacecraft Computing Research"
)
