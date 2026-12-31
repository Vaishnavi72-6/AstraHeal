from dataclasses import dataclass, asdict
from enum import IntEnum
from collections import Counter

from fault_detection.crc import CRCMonitor
from fault_detection.watchdog import Watchdog
from fault_detection.redundancy import Redundancy

from core.memory import UncorrectableMemoryError


class Severity(IntEnum):
    INFO = 1
    WARNING = 2
    HIGH = 3
    CRITICAL = 4


@dataclass(frozen=True)
class FaultReport:
    report_id: int
    time_ms: float
    source: str
    severity: Severity
    target: str
    description: str
    recommended_action: str


class FaultMonitor:
    def __init__(self):
        self.crc = CRCMonitor()
        self.watchdog = Watchdog()
        self.reports = []

    def report(
        self, time_ms, source, severity,
        target, description, action
    ):
        record = FaultReport(
            report_id=len(self.reports),
            time_ms=time_ms,
            source=source,
            severity=severity,
            target=str(target),
            description=description,
            recommended_action=action
        )

        self.reports.append(record)
        return record

    def check_integrity(self, name, state, time_ms):
        valid = self.crc.verify_state(name, state)

        if not valid:
            self.report(
                time_ms,
                "CRC32",
                Severity.WARNING,
                name,
                "State integrity violation",
                "VERIFY_OR_ROLLBACK"
            )

        return valid

    def read_memory(self, memory, address, time_ms):
        previous = memory.stats["corrected"]

        try:
            data = memory.read(address)

        except UncorrectableMemoryError:
            self.report(
                time_ms,
                "SECDED",
                Severity.HIGH,
                hex(address),
                "Uncorrectable memory error",
                "RESTORE_MEMORY"
            )

            return None

        if memory.stats["corrected"] > previous:
            self.report(
                time_ms,
                "SECDED",
                Severity.INFO,
                hex(address),
                "ECC correction reported",
                "LOG_AND_MONITOR"
            )

        return data

    def check_dmr(self, a, b, target, time_ms):
        result = Redundancy.dmr(a, b)

        if result.status == "MISMATCH":
            self.report(
                time_ms,
                "DMR",
                Severity.HIGH,
                target,
                "Redundant outputs disagree",
                "REEXECUTE"
            )

        return result

    def check_tmr(self, a, b, c, target, time_ms):
        result = Redundancy.tmr(a, b, c)

        if result.status == "MAJORITY_RECOVERY":
            self.report(
                time_ms,
                "TMR",
                Severity.WARNING,
                target,
                "Replica disagreement masked",
                "VERIFY_REPLICAS"
            )

        elif result.status == "NO_MAJORITY":
            self.report(
                time_ms,
                "TMR",
                Severity.HIGH,
                target,
                "No majority output available",
                "ROLLBACK"
            )

        return result

    def check_watchdogs(self, time_ms):
        failures = self.watchdog.check(time_ms)

        for failure in failures:
            self.report(
                time_ms,
                "WATCHDOG",
                Severity.CRITICAL,
                failure["task"],
                "Task heartbeat timeout",
                "RESTART_TASK"
            )

        return failures

    def summary(self):
        return {
            "total_reports": len(self.reports),
            "by_source": dict(Counter(
                r.source for r in self.reports
            )),
            "by_severity": dict(Counter(
                r.severity.name for r in self.reports
            ))
        }

    def export(self):
        records = []

        for report in self.reports:
            record = asdict(report)
            record["severity"] = report.severity.name
            records.append(record)

        return records
