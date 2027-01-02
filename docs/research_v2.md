# AstraHeal V2 — Research Architecture

## Research Problem

Adaptive fault-tolerant computing systems must allocate
limited computational resources while operating with
incomplete and protection-dependent fault observations.

AstraHeal V2 investigates this problem using a
spacecraft-inspired synthetic mission workload.

## Technical Contributions

- Protection-dependent Bayesian fault estimation.
- Task-specific estimation of heterogeneous fault risks.
- Resource-constrained active diagnostic allocation.
- Bounded redundant execution and recovery.
- Recovery-aware CPU reservation.
- Reliability-loss-driven SMT optimization.
- Offline configuration generation and embedded C selection.
- Optional mandatory protection for critical tasks.

## Experimental Protocol

The confirmatory campaign compares adaptive protection
against a fixed protection configuration.

- Six localized synthetic fault environments.
- Ten fresh random seeds.
- Ten observation windows per experiment.
- 120 experiments.
- 116,400 simulated computational jobs.

## Confirmatory Results

| Metric | Fixed | Adaptive |
|---|---:|---:|
| Mean weighted loss per job | 1.348866 | 1.052062 |
| Computational correctness | 91.02405% | 92.51031% |
| Modelled feasible windows | 100% | 100% |

The relative reduction in weighted loss was 22.004%.

The mean paired improvement was 0.296804.

The approximate 95% confidence interval for the
absolute paired improvement was [0.237723, 0.355885].

Adaptive protection outperformed fixed protection in
46 of 60 paired comparisons and underperformed in 14.

## Negative Findings

Uniform nonzero fault environments produced identical
optimal configurations across the tested probabilities.

Active diagnostic allocation increased observation
coverage but did not consistently improve weighted loss.

Mission-level pooled estimation was ineffective in the
tested heterogeneous fault scenarios.

These findings motivate task-specific risk estimation.

## Embedded Implementation

The V2 embedded selector uses precomputed feasible
configurations and integer-valued reliability lookup tables.

The selector does not require an onboard SMT solver,
floating-point arithmetic or dynamic memory allocation.

ARM Cortex-M4 cross-compilation produced a selector
object with 2682 bytes of text/read-only content and
zero bytes of initialized or uninitialized static data.

This excludes stack usage and complete firmware size.

## Reproducibility

Run Python tests:

    python -m pytest tests/ -q

Run confirmatory analysis:

    python -m benchmarks.analyze_confirmatory

Run conditional formal proofs:

    python -m formal_verification.proofs_v2

Generate embedded policy table:

    python -m scripts.generate_v2_policy_table

Build ARM objects:

    ./embedded/build_arm.sh

## Limitations

- Synthetic independent single-bit fault model.
- Assumed task-specific fault probabilities.
- Modelled execution-time, memory and energy costs.
- Preliminary engineering loss weights.
- No physical radiation testing.
- No measured hardware worst-case execution times.
- Abstract conditional formal proofs, not complete
  source-code verification.
- Mandatory critical-task protection is optional.
- Confirmatory experiments evaluate the unconstrained
  adaptive research architecture.
- Embedded probability estimates are supplied externally.

AstraHeal is a research prototype and is not
flight-qualified spacecraft software. Research novelty
requires further comparison against prior work.
