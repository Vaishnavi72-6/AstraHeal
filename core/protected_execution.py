from dataclasses import dataclass
import random

from core.mission import mission_compute

from fault_detection.monitor import FaultMonitor

from recovery.checkpoint import CheckpointManager
from recovery.engine import RecoveryEngine


@dataclass
class ExecutionResult:
    task: str
    mode: str
    output: int | None
    expected: int
    injected_faults: int
    detected: bool
    recovered: bool
    correct: bool
    silent_corruption: bool
    executions: int


class ProtectedExecutor:

    def __init__(self, seed=42):
        self.rng = random.Random(seed)

        self.monitor = FaultMonitor()

        self.checkpoints = CheckpointManager()

        self.recovery = RecoveryEngine(
            self.checkpoints,
            max_retries=2
        )

    def execute(
        self, task, cycle, mode,
        fault_probability=0.05
    ):
        if not 0 <= fault_probability <= 1:
            raise ValueError("Invalid fault probability")

        if mode not in (
            "NONE", "CHECKPOINT", "DMR", "TMR"
        ):
            raise ValueError("Invalid protection mode")

        # Independent experimental ground truth.
        expected = mission_compute(task, cycle)

        injected = 0
        executions = 0

        detected = False
        recovered = False

        def replica():
            nonlocal injected, executions

            executions += 1

            value = mission_compute(task, cycle)

            if self.rng.random() < fault_probability:
                value ^= 1 << self.rng.randrange(32)
                injected += 1

            return value

        if mode == "NONE":
            output = replica()

        elif mode == "CHECKPOINT":

            self.checkpoints.save(
                task,
                {"cycle": cycle},
                cycle
            )

            # Synthetic independent reference channel.
            reference = mission_compute(task, cycle)
            executions += 1

            self.monitor.crc.protect_state(
                task,
                {"output": reference}
            )

            output = replica()

            valid = self.monitor.check_integrity(
                task,
                {"output": output},
                cycle
            )

            if not valid:
                detected = True

                state = self.checkpoints.restore(task)

                for _ in range(2):
                    output = replica()

                    if self.monitor.crc.verify_state(
                        task,
                        {"output": output}
                    ):
                        recovered = True
                        break

                if not recovered:
                    output = None

        elif mode == "DMR":
            a, b = replica(), replica()

            result = self.monitor.check_dmr(
                a, b, task, cycle
            )

            output = result.output

            if result.status == "MISMATCH":
                detected = True

                for _ in range(2):
                    a, b = replica(), replica()

                    result = self.monitor.check_dmr(
                        a, b, task, cycle
                    )

                    output = result.output

                    if output is not None:
                        recovered = True
                        break

        else:
            a, b, c = replica(), replica(), replica()

            result = self.monitor.check_tmr(
                a, b, c, task, cycle
            )

            output = result.output

            detected = result.status != "AGREEMENT"

            recovered = (
                result.status == "MAJORITY_RECOVERY"
            )

        correct = output == expected

        return ExecutionResult(
            task=task,
            mode=mode,
            output=output,
            expected=expected,
            injected_faults=injected,
            detected=detected,
            recovered=recovered and correct,
            correct=correct,
            silent_corruption=(
                output is not None
                and not correct
                and not detected
            ),
            executions=executions
        )
