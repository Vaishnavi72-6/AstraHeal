import json
from pathlib import Path

from core.processor import Processor
from core.memory import Memory
from fault_detection.monitor import FaultMonitor

from fault_injection.models import FaultEvent, FaultType
from fault_injection.injector import FaultInjector


cpu = Processor()
memory = Memory()
monitor = FaultMonitor()
injector = FaultInjector(cpu, memory)

print("===== ASTRAHEAL AUTONOMOUS FAULT DETECTION =====")

# Scenario 1: Processor state corruption

cpu.write_register(0, 150)

monitor.crc.protect_state(
    "CPU_STATE", cpu.snapshot()
)

injector.inject(FaultEvent(
    0, 10, FaultType.REGISTER_UPSET, 0, (5,)
))

valid = monitor.check_integrity(
    "CPU_STATE", cpu.snapshot(), 10
)

print("\nCRC integrity valid:", valid)


# Scenario 2: Single-bit memory upset

memory.write(0, 12345)

injector.inject(FaultEvent(
    1, 20, FaultType.SEU, 0, (10,)
))

data = monitor.read_memory(memory, 0, 20)

print("ECC recovered data:", data)


# Scenario 3: Double-bit memory upset

injector.inject(FaultEvent(
    2, 30, FaultType.MBU, 0, (3, 7)
))

data = monitor.read_memory(memory, 0, 30)

print("Uncorrectable memory output:", data)


# Scenario 4: DMR disagreement

result = monitor.check_dmr(
    150, 182, "Payload", 40
)

print("DMR status:", result.status)


# Scenario 5: TMR majority recovery

result = monitor.check_tmr(
    150, 182, 150, "Attitude Control", 50
)

print("TMR status:", result.status)
print("TMR output:", result.output)


# Scenario 6: Task timeout

monitor.watchdog.register(
    "Power Management", 20, 60
)

monitor.check_watchdogs(85)


print("\n===== AUTONOMOUS FAULT REPORTS =====")

for report in monitor.reports:
    print(
        f"[{report.time_ms:>5} ms] "
        f"{report.severity.name:<9} "
        f"{report.source:<10} "
        f"{report.description}"
    )

print("\n===== DETECTION SUMMARY =====")

print(json.dumps(monitor.summary(), indent=4))

Path("results").mkdir(exist_ok=True)

with open("results/detection_report.json", "w") as file:
    json.dump(monitor.export(), file, indent=4)

print("\nReport saved: results/detection_report.json")
