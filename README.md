# AstraHeal

## Adaptive Self-Healing Onboard Computing Architecture for Radiation-Induced Faults in Resource-Constrained Spacecraft
[![Live Demo](https://img.shields.io/badge/Live_Demo-Streamlit-FF4B4B?logo=streamlit)](https://astraheal-mission-control.streamlit.app/)
[![CI](https://github.com/Vaishnavi72-6/AstraHeal/actions/workflows/ci.yml/badge.svg)](https://github.com/Vaishnavi72-6/AstraHeal/actions)
![Python](https://img.shields.io/badge/Python-3.10-blue?logo=python)
![Embedded C](https://img.shields.io/badge/Embedded-C-A8B9CC?logo=c)
![FreeRTOS](https://img.shields.io/badge/RTOS-FreeRTOS-green)
![ARM](https://img.shields.io/badge/ARM-Cortex--M4-orange)
![Z3](https://img.shields.io/badge/Formal_Verification-Z3-purple)

## Live Interactive Demonstration

Explore AstraHeal Mission Control:

**[Launch AstraHeal](https://astraheal-mission-control.streamlit.app/)**

Experiment with radiation-inspired fault injection, memory error correction,
autonomous recovery, adaptive protection, resource optimization,
mission telemetry, research benchmarks and formal verification.
AstraHeal is a research prototype for autonomous fault detection,
selective recovery and adaptive resource optimization in spacecraft
onboard computing systems.

## Problem Statement

Spacecraft onboard computers are vulnerable to radiation-induced
computational faults while operating under limited CPU, memory
and energy budgets.

AstraHeal investigates adaptive protection mechanisms based on
task criticality, observed faults and resource availability.

## System Architecture

```mermaid
flowchart TD
    A[Mission Workload] --> B[Virtual Onboard Computer]
    C[Fault Injection Engine] --> B
    B --> D[Fault Detection Engine]
    D --> E[Selective Recovery Engine]
    D --> F[Adaptive Risk Estimator]
    F --> G[Z3 Resource Optimizer]
    G --> B
    E --> H[System Health Controller]
    H --> I[Normal Mode]
    H --> J[Degraded Mode]
    H --> K[Safe Mode]
    H --> L[Mission Control Dashboard]
```

## Key Features

- Virtual 32-bit spacecraft processor
- SECDED error correction and memory scrubbing
- Radiation-inspired fault injection
- CRC32 integrity monitoring
- DMR and TMR protection
- Autonomous checkpoint recovery
- Watchdog supervision
- Criticality-aware real-time scheduling
- Z3 adaptive resource optimization
- Formal safety property verification
- Native C fault-tolerance middleware
- FreeRTOS autonomous mission execution
- ARM Cortex-M4 cross-compilation
- Comparative research benchmarking
- Interactive mission control dashboard

## Technology Stack

| Domain | Technology |
|---|---|
| Simulation | Python |
| Embedded Systems | C11 |
| RTOS | FreeRTOS |
| Optimization | Z3 SMT Solver |
| Architecture | ARM Cortex-M4 |
| Build System | CMake and Ninja |
| Analytics | NumPy, Pandas, SciPy |
| Dashboard | Streamlit and Plotly |
| Testing | Pytest, CTest, Valgrind |

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Launch Dashboard

```bash
python -m streamlit run dashboard/app.py
```

## Run Tests

```bash
python -m pytest tests/ -v
```

## Run Benchmark Campaign

```bash
python -m benchmarks.run_benchmark --seeds 30 --windows 10
python -m benchmarks.analyze
python -m benchmarks.plot_results
```

## Embedded Build

```bash

cmake -S . -B build -G Ninja
cmake --build build
ctest --test-dir build --output-on-failure
```

## ARM Cross-Compilation

```bash
./embedded/build_arm.sh
```

## Research Evaluation

AstraHeal compares six protection architectures:

- Unprotected execution
- Static checkpointing
- Static DMR
- Static TMR
- Fixed criticality protection
- Adaptive AstraHeal protection

Evaluation includes computational correctness, silent data
corruption, recovery success, computational overhead and
modeled resource feasibility.

## Limitations

AstraHeal is a research prototype, not flight-qualified software.
Fault probabilities are synthetic and resource costs are modeled.
Physical radiation testing and hardware validation remain future work.

## Author

Vaishnavi

Electronics and Communication Engineering

## AstraHeal V2 — Research Extension

AstraHeal V2 introduces observation-aware Bayesian fault
estimation, bounded recovery, reliability-loss-driven SMT
optimization and an integer-only embedded policy selector.

### Confirmatory Results

- 120 controlled simulation experiments
- 116,400 simulated computational jobs
- 22.004% lower modelled weighted loss than fixed protection
- 46 wins across 60 paired comparisons
- 100% modelled resource-feasible observation windows
- 2,682-byte ARM Cortex-M4 selector object-code footprint

Results are specific to the tested synthetic fault model
and experimental conditions.

[Read the V2 research documentation](docs/research_v2.md)
