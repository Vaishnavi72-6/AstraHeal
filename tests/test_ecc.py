import pytest
from itertools import combinations

from fault_detection.ecc import SECDED
from core.memory import Memory, UncorrectableMemoryError


VALUES = [
    0,
    1,
    123456789,
    0xAAAAAAAA,
    0x55555555,
    0xFFFFFFFF
]


@pytest.mark.parametrize("value", VALUES)
def test_normal_operation(value):
    code = SECDED.encode(value)
    data, status, _ = SECDED.decode(code)

    assert data == value
    assert status == "CLEAN"


@pytest.mark.parametrize("value", VALUES)
def test_all_single_bit_errors(value):
    code = SECDED.encode(value)

    for bit in range(39):
        corrupted = code ^ (1 << bit)

        data, status, corrected = SECDED.decode(
            corrupted
        )

        assert data == value
        assert status == "CORRECTED"
        assert corrected == code


@pytest.mark.parametrize("value", VALUES)
def test_all_double_bit_errors(value):
    code = SECDED.encode(value)

    for a, b in combinations(range(39), 2):
        corrupted = code ^ (1 << a) ^ (1 << b)

        data, status, _ = SECDED.decode(corrupted)

        assert data is None
        assert status == "UNCORRECTABLE"


def test_memory_scrubbing():
    memory = Memory(64)

    memory.write(0, 123)
    memory.inject_bit_flip(0, 10)

    assert memory.read(0) == 123
    assert memory.read(0) == 123
    assert memory.stats["corrected"] == 1


def test_uncorrectable_memory():
    memory = Memory(64)

    memory.write(0, 123)
    memory.inject_bit_flip(0, 3)
    memory.inject_bit_flip(0, 7)

    with pytest.raises(UncorrectableMemoryError):
        memory.read(0)
