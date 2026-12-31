from dataclasses import dataclass, asdict
from collections import Counter
from enum import Enum
from time import perf_counter_ns


class SystemMode(str, Enum):
    NORMAL = "NORMAL"
    DEGRADED = "DEGRADED"
    SAFE_MODE = "SAFE_MODE"


@dataclass
class RecoveryRecord:
    recovery_id: int
    report_id: int
    component: str
    strategy: str
    success: bool
    attempts: int
    latency_us: float
    system_mode: str
    error: str


class RecoveryEngine:
    def __init__(self, checkpoints, max_retries=2):
        if max_retries < 1:
            raise ValueError("Invalid retry limit")

        self.checkpoints = checkpoints
        self.max_retries = max_retries
        self.mode = SystemMode.NORMAL

        self.components = {}
        self.handlers = {}
        self.history = []
        self.processed = {}

    def register_component(
        self, name, snapshot, restore
    ):
        self.components[name] = {
            "snapshot": snapshot,
            "restore": restore
        }

    def register_handler(
        self, strategy, handler, verifier
    ):
        self.handlers[strategy] = (
            handler, verifier
        )

    def checkpoint(self, component, time_ms):
        state = self.components[
            component
        ]["snapshot"]()

        return self.checkpoints.save(
            component, state, time_ms
        )

    def rollback(self, component):
        state = self.checkpoints.restore(component)

        self.components[
            component
        ]["restore"](state)

        actual = self.components[
            component
        ]["snapshot"]()

        return actual == state

    def recover(self, report):
        if report.report_id in self.processed:
            return self.processed[report.report_id]

        start = perf_counter_ns()

        strategy = report.recommended_action
        component = report.target

        success = False
        attempts = 0
        error = ""

        if strategy == "LOG_AND_MONITOR":
            success = True

        elif self.mode == SystemMode.SAFE_MODE:
            error = "Automatic recovery inhibited"

        else:
            self.mode = SystemMode.DEGRADED

            for attempt in range(
                1, self.max_retries + 1
            ):
                attempts = attempt

                try:
                    if strategy in (
                        "VERIFY_OR_ROLLBACK",
                        "RESTORE_MEMORY",
                        "ROLLBACK"
                    ):
                        success = self.rollback(
                            component
                        )

                    elif strategy in self.handlers:
                        handler, verifier = (
                            self.handlers[strategy]
                        )

                        handler(report)
                        success = bool(
                            verifier(report)
                        )

                    else:
                        raise RuntimeError(
                            "Unsupported recovery strategy"
                        )

                    if success:
                        error = ""
                        break

                    error = "Verification failed"

                except Exception as exc:
                    error = str(exc)

            self.mode = (
                SystemMode.NORMAL
                if success
                else SystemMode.SAFE_MODE
            )

        latency = (
            perf_counter_ns() - start
        ) / 1000

        record = RecoveryRecord(
            recovery_id=len(self.history),
            report_id=report.report_id,
            component=component,
            strategy=strategy,
            success=success,
            attempts=attempts,
            latency_us=latency,
            system_mode=self.mode.value,
            error=error
        )

        self.history.append(record)
        self.processed[report.report_id] = record

        return record

    def summary(self):
        total = len(self.history)

        successful = sum(
            record.success
            for record in self.history
        )

        return {
            "total_actions": total,
            "successful": successful,
            "failed": total - successful,
            "action_success_rate": (
                successful / total if total else 0
            ),
            "system_mode": self.mode.value,
            "strategies": dict(Counter(
                record.strategy
                for record in self.history
            )),
            "mean_latency_us": (
                sum(
                    r.latency_us
                    for r in self.history
                ) / total if total else 0
            ),
            "checkpoint_bytes":
                self.checkpoints.storage_bytes()
        }

    def export(self):
        return [
            asdict(record)
            for record in self.history
        ]
