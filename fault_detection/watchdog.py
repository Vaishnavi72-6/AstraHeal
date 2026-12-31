from dataclasses import dataclass


@dataclass
class WatchdogEntry:
    timeout_ms: int
    last_heartbeat: int
    expired: bool = False


class Watchdog:
    def __init__(self):
        self.entries = {}

    def register(self, task, timeout_ms, time_ms=0):
        if timeout_ms <= 0 or time_ms < 0:
            raise ValueError("Invalid watchdog timing")

        self.entries[task] = WatchdogEntry(
            timeout_ms=timeout_ms,
            last_heartbeat=time_ms
        )

    def heartbeat(self, task, time_ms):
        entry = self.entries[task]

        if time_ms < entry.last_heartbeat:
            raise ValueError("Non-monotonic time")

        entry.last_heartbeat = time_ms
        entry.expired = False

    def check(self, time_ms):
        failures = []

        for task, entry in self.entries.items():

            elapsed = time_ms - entry.last_heartbeat

            if elapsed < 0:
                raise ValueError("Non-monotonic time")

            if (
                elapsed >= entry.timeout_ms
                and not entry.expired
            ):
                entry.expired = True

                failures.append({
                    "task": task,
                    "time_ms": time_ms,
                    "elapsed_ms": elapsed,
                    "timeout_ms": entry.timeout_ms
                })

        return failures
