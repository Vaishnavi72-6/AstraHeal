import pytest

from core.processor import Processor
from core.memory import Memory, UncorrectableMemoryError

from fault_injection.models import FaultType, FaultEvent
from fault_injection.generator import FaultGenerator
from fault_injection.injector import FaultInjector


def test_reproducibility():
    a = FaultGenerator(rate=10, seed=42)
    b = FaultGenerator(rate=10, seed=42)

    assert a.generate(10000) == b.generate(10000)


def test_zero_fault_rate():
    generator = FaultGenerator(rate=0)

    assert generator.generate(10000) == []


def test_event_order():
    events = FaultGenerator(
        rate=10
    ).generate(10000)

    times = [event.time_ms for event in events]

    assert times == sorted(times)
    assert all(0 <= t < 10000 for t in times)


def test_single_bit_injection():
    cpu = Processor()
    memory = Memory(64)
    injector = FaultInjector(cpu, memory)

    memory.write(0, 123)

    event = FaultEvent(
        0, 1.0, FaultType.SEU, 0, (5,)
    )

    injector.inject(event)

    assert memory.read(0) == 123
    assert memory.stats["corrected"] == 1


def test_double_bit_injection():
    cpu = Processor()
    memory = Memory(64)
    injector = FaultInjector(cpu, memory)

    event = FaultEvent(
        0, 1.0, FaultType.MBU, 0, (3, 7)
    )

    injector.inject(event)

    with pytest.raises(UncorrectableMemoryError):
        memory.read(0)


def test_register_injection():
    cpu = Processor()
    memory = Memory(64)
    injector = FaultInjector(cpu, memory)

    cpu.write_register(0, 100)

    event = FaultEvent(
        0, 1.0, FaultType.REGISTER_UPSET, 0, (5,)
    )

    injector.inject(event)

    assert cpu.read_register(0) == (100 ^ 32)


def test_transient_injection():
    cpu = Processor()
    memory = Memory(64)
    injector = FaultInjector(cpu, memory)

    event = FaultEvent(
        0, 1.0, FaultType.SET, 0, (3,)
    )

    assert injector.inject_transient(
        event, 150
    ) == (150 ^ 8)

    assert cpu.read_register(0) == 0


def test_invalid_fault_rate():
    with pytest.raises(ValueError):
        FaultGenerator(rate=-1)


def test_invalid_fault_bits():
    with pytest.raises(ValueError):
        FaultEvent(
            0, 1.0, FaultType.SEU, 0, (39,)
        )
