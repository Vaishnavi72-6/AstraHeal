import json
from pathlib import Path

from core.processor import Processor
from core.memory import Memory

from fault_detection.monitor import (
    FaultMonitor, Severity
)

from recovery.checkpoint import CheckpointManager
from recovery.engine import RecoveryEngine


cpu = Processor()
memory = Memory()
monitor = FaultMonitor()

checkpoints = CheckpointManager(max_versions=3)

engine = RecoveryEngine(
    checkpoints,
    max_retries=2
)

print("===== ASTRAHEAL SELF-HEALING ENGINE =====")

# Register processor recovery component

engine.register_component(
    "CPU_STATE",
    cpu.snapshot,
    cpu.restore
)

# Register individual memory word

address = 0x1000

engine.register_component(
    hex(address),
    lambda: {"value": memory.read(address)},
    lambda state: memory.write(
        address, state["value"]
    )
)

# Establish known-good system state

cpu.write_register(0, 150)
memory.write(address, 123456)

engine.checkpoint("CPU_STATE", 0)
engine.checkpoint(hex(address), 0)

monitor.crc.protect_state(
    "CPU_STATE", cpu.snapshot()
)

# Scenario 1: Processor register upset

print("\n--- PROCESSOR CORRUPTION ---")

cpu.inject_bit_flip(0, 5)

print("Corrupted register:", cpu.read_register(0))

monitor.check_integrity(
    "CPU_STATE", cpu.snapshot(), 10
)

record = engine.recover(monitor.reports[-1])

print("Recovery successful:", record.success)
print("Recovered register:", cpu.read_register(0))
print("Memory preserved:", memory.read(address))


# Scenario 2: Double-bit memory upset

print("\n--- MEMORY CORRUPTION ---")

memory.inject_bit_flip(address, 3)
memory.inject_bit_flip(address, 7)

monitor.read_memory(memory, address, 20)

record = engine.recover(monitor.reports[-1])

print("Recovery successful:", record.success)
print("Recovered memory:", memory.read(address))
print("Processor preserved:", cpu.read_register(0))


# Scenario 3: Corrupted latest checkpoint

print("\n--- CHECKPOINT FALLBACK ---")

latest = engine.checkpoint("CPU_STATE", 30)

latest.payload = b"corrupted checkpoint"

cpu.inject_bit_flip(0, 8)

monitor.check_integrity(
    "CPU_STATE", cpu.snapshot(), 40
)

record = engine.recover(monitor.reports[-1])

print("Recovery successful:", record.success)
print("Restored register:", cpu.read_register(0))
print(
    "Restored checkpoint version:",
    checkpoints.latest_valid("CPU_STATE").version
)


# Scenario 4: Simulated task timeout and restart

print("\n--- WATCHDOG TASK RESTART ---")

task_state = {"running": False}

monitor.watchdog.register(
    "Power Management", 20, 50
)

monitor.check_watchdogs(75)


def restart_task(report):
    task_state["running"] = True
    monitor.watchdog.heartbeat(
        report.target,
        int(report.time_ms)
    )


def verify_task(report):
    return task_state["running"]


engine.register_handler(
    "RESTART_TASK",
    restart_task,
    verify_task
)

record = engine.recover(monitor.reports[-1])

print("Restart successful:", record.success)
print("Task running:", task_state["running"])


# Scenario 5: Unrecoverable component

print("\n--- RECOVERY ESCALATION ---")

report = monitor.report(
    100,
    "CRC32",
    Severity.HIGH,
    "UNKNOWN_COMPONENT",
    "No valid checkpoint available",
    "ROLLBACK"
)

record = engine.recover(report)

print("Recovery successful:", record.success)
print("Recovery attempts:", record.attempts)
print("System mode:", engine.mode.value)


print("\n===== RECOVERY SUMMARY =====")

print(json.dumps(engine.summary(), indent=4))

Path("results").mkdir(exist_ok=True)

with open("results/recovery_report.json", "w") as file:
    json.dump(engine.export(), file, indent=4)

print("\nRecovery report saved successfully")
