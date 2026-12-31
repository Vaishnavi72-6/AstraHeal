import pytest

from formal_verification.proofs import run_all

from formal_verification.counterexamples import (
    tmr_double_fault
)

from core.mission import mission_compute
from core.protected_execution import ProtectedExecutor
from core.workload import spacecraft_workload


@pytest.mark.parametrize("index", range(6))
def test_formal_property(index):
    result = run_all()[index]

    assert result["verified"]
    assert result["status"] == "unsat"


def test_tmr_counterexample():
    result = tmr_double_fault()

    assert result["counterexample_found"]

    assert result["voted_output"] != result["correct"]


def test_mission_determinism():
    for task in spacecraft_workload():

        assert (
            mission_compute(task.name, 10)
            == mission_compute(task.name, 10)
        )


@pytest.mark.parametrize(
    "mode",
    ["NONE", "CHECKPOINT", "DMR", "TMR"]
)
def test_fault_free_execution(mode):
    executor = ProtectedExecutor()

    result = executor.execute(
        "Attitude Control",
        10,
        mode,
        fault_probability=0
    )

    assert result.correct
    assert result.injected_faults == 0
    assert not result.silent_corruption


def test_unprotected_corruption():
    executor = ProtectedExecutor()

    result = executor.execute(
        "Attitude Control",
        10,
        "NONE",
        fault_probability=1
    )

    assert not result.correct
    assert result.silent_corruption


def test_checkpoint_retry_failure():
    executor = ProtectedExecutor()

    result = executor.execute(
        "Attitude Control",
        10,
        "CHECKPOINT",
        fault_probability=1
    )

    assert result.detected
    assert not result.correct
    assert result.output is None


def test_reproducibility():
    a = ProtectedExecutor(seed=42)
    b = ProtectedExecutor(seed=42)

    for cycle in range(20):
        assert a.execute(
            "Attitude Control", cycle, "TMR", 0.3
        ) == b.execute(
            "Attitude Control", cycle, "TMR", 0.3
        )


def test_invalid_mode():
    executor = ProtectedExecutor()

    with pytest.raises(ValueError):
        executor.execute(
            "Attitude Control", 10, "INVALID"
        )


def test_invalid_probability():
    executor = ProtectedExecutor()

    with pytest.raises(ValueError):
        executor.execute(
            "Attitude Control", 10, "TMR", 1.5
        )
