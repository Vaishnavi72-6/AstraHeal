from core.mission import mission_compute
from fault_detection.redundancy import Redundancy
from benchmarks.fault_model import fault_mask
from benchmarks.execution import BenchmarkResult


def maximum_executions(mode, dmr_attempts=2):

    if not isinstance(dmr_attempts, int) or dmr_attempts < 1:
        raise ValueError("Invalid retry limit")

    limits = {
        "NONE": 1,
        "DMR": 2 * dmr_attempts,
        "TMR": 3
    }

    if mode not in limits:
        raise ValueError("Unsupported protection mode")

    return limits[mode]


def execute_bounded_job(
    task,
    cycle,
    mode,
    probability,
    seed,
    dmr_attempts=2
):

    limit = maximum_executions(mode, dmr_attempts)

    executions = 0
    injected = 0
    detected = False
    output = None

    def replica():

        nonlocal executions, injected

        if executions >= limit:
            raise RuntimeError("Execution budget exceeded")

        mask = fault_mask(
            seed, task, cycle,
            executions, probability
        )

        executions += 1
        injected += int(mask != 0)

        return mission_compute(task, cycle) ^ mask

    if mode == "NONE":
        output = replica()

    elif mode == "DMR":

        for _ in range(dmr_attempts):

            result = Redundancy.dmr(
                replica(), replica()
            )

            if result.output is not None:
                output = result.output
                break

            detected = True

    elif mode == "TMR":

        result = Redundancy.tmr(
            replica(), replica(), replica()
        )

        output = result.output
        detected = result.status != "AGREEMENT"

    # Reference output is used only for experimental
    # evaluation, not runtime detection or recovery.
    expected = mission_compute(task, cycle)

    correct = output == expected
    wrong = output is not None and not correct

    return BenchmarkResult(
        correct=correct,
        detected=detected,
        recovered=detected and correct,
        silent_corruption=wrong and not detected,
        wrong_output=wrong,
        rejected=output is None,
        executions=executions,
        injected_faults=injected
    )
