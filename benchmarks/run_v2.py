import argparse
from collections import Counter
from math import lcm

from core.workload import spacecraft_workload

from adaptive_engine.observation_risk import (
    ObservationRiskEstimator
)

from adaptive_engine.optimizer_v2 import (
    RecoveryAwareOptimizer
)

from benchmarks.bounded_execution import (
    execute_bounded_job
)


from adaptive_engine.active_observation import (
    ActiveObservationController
)


def run_v2(
    probability, seed, windows,
    adaptive=True, probes=False, pooled=False,
    task_probabilities=None
):

    if windows < 1:
        raise ValueError("Windows must be positive")

    tasks = spacecraft_workload()

    task_probabilities = dict(task_probabilities or {})

    known_tasks = {t.name for t in tasks}

    if not set(task_probabilities) <= known_tasks:
        raise ValueError("Unknown fault injection task")

    if not 0 <= probability <= 1:
        raise ValueError("Invalid background probability")

    if any(
        not 0 <= p <= 1
        for p in task_probabilities.values()
    ):
        raise ValueError("Invalid task probability")
    horizon = lcm(*(t.period for t in tasks))

    risk = ObservationRiskEstimator()
    optimizer = RecoveryAwareOptimizer(tasks)

    if pooled and (not adaptive or probes):
        raise ValueError(
            "Use pooled estimation without probes"
        )

    if probes and not adaptive:
        raise ValueError("Probing requires adaptation")

    controller = ActiveObservationController(tasks)
    totals = Counter()
    cpu_reserved = []
    cpu_actual = []
    feasible_windows = 0

    initial = {
        t.name: risk.estimate(
                    "__MISSION__" if pooled else t.name
                )
        for t in tasks
    }

    configurations = []

    for window in range(windows):

        probabilities = (
            {
                t.name: risk.estimate(
                    "__MISSION__" if pooled else t.name
                )
                for t in tasks
            }
            if adaptive else initial
        )

        if probes:
            plan, probed_task = controller.select_plan(
                optimizer, probabilities, window
            )

            totals["probe_windows"] += int(
                probed_task is not None
            )

        else:
            plan = optimizer.optimize(probabilities)

        if plan["status"] != "OPTIMAL":
            raise RuntimeError(
                f"Protection allocation failed: {plan}"
            )

        configuration = plan["configuration"]
        configurations.append(configuration.copy())

        cpu_reserved.append(plan["cpu_percent"])
        feasible_windows += int(plan["feasible"])

        actual_time = 0

        for task in tasks:

            selected = configuration[task.name]

            mode = (
                "DMR"
                if selected == "DMR_RETRY"
                else selected
            )

            attempts = (
                2 if selected == "DMR_RETRY" else 1
            )

            releases = horizon // task.period
            detected = 0

            for job in range(releases):

                cycle = (
                    window * horizon
                    + job * task.period
                )

                result = execute_bounded_job(
                    task.name,
                    cycle,
                    mode,
                    task_probabilities.get(
                        task.name, probability
                    ),
                    seed,
                    dmr_attempts=attempts
                )

                totals["jobs"] += 1
                totals["correct"] += result.correct
                totals["wrong"] += result.wrong_output
                totals["rejected"] += result.rejected
                totals["detected"] += result.detected
                totals["recovered"] += result.recovered
                totals["silent"] += result.silent_corruption

                totals["observed_jobs"] += int(
                    mode in ("DMR", "TMR")
                )

                totals["weighted_loss"] += (
                    int(task.criticality) *
                    (
                        10 * result.wrong_output
                        + 3 * result.rejected
                    )
                )

                actual_time += (
                    result.executions
                    * task.execution_time
                )

                detected += result.detected

                totals[selected] += 1

            if adaptive:

                risk.update(
                    "__MISSION__" if pooled else task.name,
                    mode,
                    releases,
                    detected
                )

        actual_percent = 100 * actual_time / horizon

        if actual_percent > plan["cpu_percent"] + 1e-9:
            raise RuntimeError("CPU reservation exceeded")

        cpu_actual.append(actual_percent)

        controller.record(configuration, window)

    jobs = totals["jobs"]

    return {
        "architecture": (
            "V2_POOLED" if pooled else "V2_PROBE" if probes else (
                "V2_ADAPTIVE" if adaptive else "V2_FIXED"
            )
        ),
        "fault_probability": probability,
        "seed": seed,
        "windows": windows,
        "jobs": jobs,
        "correctness_percent": 100 * totals["correct"] / jobs,
        "wrong_output_percent": 100 * totals["wrong"] / jobs,
        "rejection_percent": 100 * totals["rejected"] / jobs,
        "sdc_percent": 100 * totals["silent"] / jobs,
        "weighted_loss_per_job": totals["weighted_loss"] / jobs,
        "mean_reserved_cpu": sum(cpu_reserved) / windows,
        "mean_executed_cpu_demand": sum(cpu_actual) / windows,
        "feasible_windows_percent": (
            100 * feasible_windows / windows
        ),
        "probe_windows": totals["probe_windows"],
        "tasks_observed": sum(
            t >= 0 for t in controller.last_observed.values()
        ),
        "observed_jobs": totals["observed_jobs"],
        "final_risk_estimates": {
            task.name: risk.estimate(
                "__MISSION__" if pooled else task.name
            )
            for task in tasks
        },
        "final_configuration": configurations[-1],
        "none_jobs": totals["NONE"],
        "dmr_jobs": totals["DMR"],
        "tmr_jobs": totals["TMR"],
        "dmr_retry_jobs": totals["DMR_RETRY"],
        "configuration_changes": sum(
            a != b
            for a, b in zip(
                configurations,
                configurations[1:]
            )
        )
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--probability", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--windows", type=int, default=3)

    args = parser.parse_args()

    for adaptive in (False, True):

        result = run_v2(
            args.probability,
            args.seed,
            args.windows,
            adaptive
        )

        print("\n" + result["architecture"])
        print("-" * 40)

        for key, value in result.items():
            print(f"{key}: {value}")


if __name__ == "__main__":
    main()
