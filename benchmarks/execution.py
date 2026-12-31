from dataclasses import dataclass

from core.mission import mission_compute
from fault_detection.redundancy import Redundancy
from fault_detection.crc import CRCMonitor
from benchmarks.fault_model import fault_mask


@dataclass
class BenchmarkResult:

    correct: bool
    detected: bool
    recovered: bool
    silent_corruption: bool
    wrong_output: bool
    rejected: bool
    executions: int
    injected_faults: int


def execute_job(
    task,
    cycle,
    mode,
    probability,
    seed
):

    expected = mission_compute(task, cycle)

    executions = 0
    injected = 0
    detected = False

    def replica():

        nonlocal executions, injected

        index = executions
        executions += 1

        mask = fault_mask(
            seed,
            task,
            cycle,
            index,
            probability
        )

        if mask:
            injected += 1

        return mission_compute(task, cycle) ^ mask

    output = None

    if mode == "NONE":

        output = replica()

    elif mode == "CHECKPOINT":

        # Model assumption:
        # a trusted reference is available.
        reference = expected

        # Account for reference computation.
        executions += 1

        reference_crc = CRCMonitor.checksum(
            reference.to_bytes(4, "little")
        )

        for attempt in range(3):

            candidate = replica()

            candidate_crc = CRCMonitor.checksum(
                candidate.to_bytes(4, "little")
            )

            if candidate_crc == reference_crc:

                output = candidate
                break

            detected = True

    elif mode == "DMR":

        for attempt in range(3):

            result = Redundancy.dmr(
                replica(),
                replica()
            )

            if result.output is not None:

                output = result.output
                break

            detected = True

    elif mode == "TMR":

        result = Redundancy.tmr(
            replica(),
            replica(),
            replica()
        )

        output = result.output

        detected = (
            result.status != "AGREEMENT"
        )

    else:

        raise ValueError(
            f"Unknown protection mode: {mode}"
        )

    correct = output == expected

    wrong_output = (
        output is not None and not correct
    )

    return BenchmarkResult(

        correct=correct,

        detected=detected,

        recovered=detected and correct,

        silent_corruption=(
            wrong_output and not detected
        ),

        wrong_output=wrong_output,

        rejected=output is None,

        executions=executions,

        injected_faults=injected
    )
