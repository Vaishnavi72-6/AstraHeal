import pytest

from core.processor import Processor
from core.memory import Memory

from recovery.checkpoint import CheckpointManager
from recovery.engine import RecoveryEngine, SystemMode

from fault_detection.monitor import (
    FaultMonitor, Severity
)


def make_report(target, strategy="ROLLBACK"):
    monitor = FaultMonitor()

    return monitor.report(
        10, "TEST", Severity.HIGH,
        target, "Test fault", strategy
    )


def test_checkpoint_restore():
    manager = CheckpointManager()
    manager.save("CPU", {"R0": 100}, 0)

    assert manager.restore("CPU") == {"R0": 100}


def test_checkpoint_versioning():
    manager = CheckpointManager()

    manager.save("CPU", {"R0": 100}, 0)
    manager.save("CPU", {"R0": 200}, 10)

    assert manager.latest_valid("CPU").version == 2


def test_checkpoint_fallback():
    manager = CheckpointManager()

    manager.save("CPU", {"R0": 100}, 0)

    latest = manager.save(
        "CPU", {"R0": 200}, 10
    )

    latest.payload = b"corrupted"

    assert manager.restore("CPU") == {"R0": 100}


def test_all_checkpoints_corrupted():
    manager = CheckpointManager()

    checkpoint = manager.save(
        "CPU", {"R0": 100}, 0
    )

    checkpoint.payload = b"invalid"

    with pytest.raises(RuntimeError):
        manager.restore("CPU")


def test_checkpoint_limit():
    manager = CheckpointManager(max_versions=3)

    for i in range(5):
        manager.save("CPU", {"R0": i}, i)

    assert len(manager.history["CPU"]) == 3


def test_processor_recovery():
    cpu = Processor()

    engine = RecoveryEngine(
        CheckpointManager()
    )

    engine.register_component(
        "CPU", cpu.snapshot, cpu.restore
    )

    cpu.write_register(0, 150)

    engine.checkpoint("CPU", 0)

    cpu.inject_bit_flip(0, 5)

    result = engine.recover(
        make_report("CPU")
    )

    assert result.success
    assert cpu.read_register(0) == 150
    assert engine.mode == SystemMode.NORMAL


def test_selective_memory_recovery():
    memory = Memory(64)

    engine = RecoveryEngine(
        CheckpointManager()
    )

    memory.write(0, 100)
    memory.write(4, 200)

    engine.register_component(
        "0x0",
        lambda: {"value": memory.read(0)},
        lambda state: memory.write(
            0, state["value"]
        )
    )

    engine.checkpoint("0x0", 0)

    memory.inject_bit_flip(0, 3)
    memory.inject_bit_flip(0, 7)

    memory.write(4, 300)

    result = engine.recover(
        make_report("0x0", "RESTORE_MEMORY")
    )

    assert result.success
    assert memory.read(0) == 100
    assert memory.read(4) == 300


def test_recovery_retry_limit():
    engine = RecoveryEngine(
        CheckpointManager(),
        max_retries=2
    )

    result = engine.recover(
        make_report("UNKNOWN")
    )

    assert not result.success
    assert result.attempts == 2
    assert engine.mode == SystemMode.SAFE_MODE


def test_duplicate_report():
    engine = RecoveryEngine(
        CheckpointManager()
    )

    report = make_report(
        "CPU", "LOG_AND_MONITOR"
    )

    first = engine.recover(report)
    second = engine.recover(report)

    assert first == second
    assert len(engine.history) == 1


def test_custom_restart_handler():
    engine = RecoveryEngine(
        CheckpointManager()
    )

    state = {"running": False}

    def restart(report):
        state["running"] = True

    engine.register_handler(
        "RESTART_TASK",
        restart,
        lambda report: state["running"]
    )

    result = engine.recover(
        make_report("Task", "RESTART_TASK")
    )

    assert result.success
    assert state["running"]


def test_failed_verification():
    engine = RecoveryEngine(
        CheckpointManager(),
        max_retries=2
    )

    engine.register_handler(
        "RESTART_TASK",
        lambda report: None,
        lambda report: False
    )

    result = engine.recover(
        make_report("Task", "RESTART_TASK")
    )

    assert not result.success
    assert result.attempts == 2
    assert engine.mode == SystemMode.SAFE_MODE


def test_checkpoint_independence():
    manager = CheckpointManager()

    state = {"R0": [100]}

    manager.save("CPU", state, 0)

    state["R0"][0] = 200

    assert manager.restore("CPU") == {
        "R0": [100]
    }
