from collections import Counter
from pathlib import Path
import csv

from core.processor import Processor
from core.memory import Memory, UncorrectableMemoryError

from fault_injection.models import FaultType
from fault_injection.generator import FaultGenerator
from fault_injection.injector import FaultInjector


cpu = Processor()
memory = Memory()

generator = FaultGenerator(
    rate=10,
    seed=42,
    memory_size=memory.size_bytes
)

injector = FaultInjector(cpu, memory)

events = generator.generate(10000)

outcomes = Counter()

print("===== ASTRAHEAL FAULT CAMPAIGN =====")
print("Duration: 10000 ms")
print("Random seed: 42")
print("Generated faults:", len(events))

for event in events:

    if event.fault_type == FaultType.SET:
        expected = 150

        corrupted = injector.inject_transient(
            event, expected
        )

        if corrupted != expected:
            outcomes["SET_CORRUPTION"] += 1

        continue

    injector.inject(event)

    if event.fault_type in (
        FaultType.SEU,
        FaultType.MBU
    ):
        try:
            previous = memory.stats["corrected"]

            memory.read(event.target)

            if memory.stats["corrected"] > previous:
                outcomes["ECC_CORRECTED"] += 1
            else:
                outcomes["ECC_NO_ERROR_REPORTED"] += 1

        except UncorrectableMemoryError:
            outcomes["ECC_UNCORRECTABLE"] += 1

    else:
        outcomes["REGISTER_CORRUPTION"] += 1


print("\n===== FAULT DISTRIBUTION =====")

for name, count in Counter(
    event.fault_type.value for event in events
).items():
    print(f"{name}: {count}")


print("\n===== OBSERVED OUTCOMES =====")

for name, count in outcomes.items():
    print(f"{name}: {count}")


print("\n===== MEMORY STATISTICS =====")

for key, value in memory.get_statistics().items():
    print(f"{key}: {value}")


Path("results").mkdir(exist_ok=True)

path = Path("results/fault_campaign.csv")

fields = [
    "event_id",
    "time_ms",
    "fault_type",
    "target",
    "bits",
    "before",
    "after"
]

with path.open("w", newline="") as file:
    writer = csv.DictWriter(
        file, fieldnames=fields
    )

    writer.writeheader()
    writer.writerows(injector.history)

print("\nEvent log saved:", path)
