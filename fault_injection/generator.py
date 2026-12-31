import random
import math

from fault_injection.models import FaultType, FaultEvent


class FaultGenerator:
    def __init__(self, rate=5.0, seed=42,
                 memory_size=65536):

        if not math.isfinite(rate) or rate < 0:
            raise ValueError("Invalid fault rate")

        if memory_size <= 0 or memory_size % 4:
            raise ValueError("Invalid memory size")

        self.rate = rate
        self.seed = seed
        self.memory_size = memory_size

        self.types = [
            FaultType.SEU,
            FaultType.MBU,
            FaultType.REGISTER_UPSET,
            FaultType.SET
        ]

        self.weights = [0.55, 0.15, 0.20, 0.10]

    def generate(self, duration_ms):
        if not math.isfinite(duration_ms) or duration_ms < 0:
            raise ValueError("Invalid duration")

        if self.rate == 0:
            return []

        rng = random.Random(self.seed)

        events = []
        time_ms = 0.0

        while True:
            interval = rng.expovariate(self.rate) * 1000
            time_ms += interval

            if time_ms >= duration_ms:
                break

            fault_type = rng.choices(
                self.types,
                weights=self.weights,
                k=1
            )[0]

            if fault_type in (
                FaultType.SEU,
                FaultType.MBU
            ):
                target = rng.randrange(
                    0, self.memory_size, 4
                )

                count = (
                    1 if fault_type == FaultType.SEU
                    else rng.randint(2, 4)
                )

                bits = tuple(sorted(
                    rng.sample(range(39), count)
                ))

            else:
                target = rng.randrange(16)
                bits = (rng.randrange(32),)

            events.append(
                FaultEvent(
                    event_id=len(events),
                    time_ms=time_ms,
                    fault_type=fault_type,
                    target=target,
                    bits=bits
                )
            )

        return events
