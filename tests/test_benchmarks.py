import pytest

from benchmarks.execution import execute_job
from benchmarks.fault_model import fault_mask
from benchmarks.run_benchmark import run_experiment


@pytest.mark.parametrize(
    "mode",
    ["NONE", "CHECKPOINT", "DMR", "TMR"]
)
def test_fault_free_execution(mode):

    result = execute_job(
        "Attitude Control",
        10,
        mode,
        0,
        42
    )

    assert result.correct
    assert not result.silent_corruption


def test_unprotected_corruption():

    result = execute_job(
        "Attitude Control",
        10,
        "NONE",
        1,
        42
    )

    assert not result.correct
    assert result.silent_corruption


def test_reproducible_faults():

    args = (
        42, "Attitude Control", 10, 0, 0.5
    )

    assert fault_mask(*args) == fault_mask(*args)


def test_no_fault_mask():

    assert fault_mask(
        42, "Power Management", 10, 0, 0
    ) == 0


def test_full_fault_mask():

    mask = fault_mask(
        42, "Power Management", 10, 0, 1
    )

    assert mask.bit_count() == 1


def test_checkpoint_rejection():

    result = execute_job(
        "Attitude Control",
        10,
        "CHECKPOINT",
        1,
        42
    )

    assert result.rejected
    assert result.detected


def test_unprotected_resource_budget():

    result = run_experiment(
        "UNPROTECTED", 0, 42, 1
    )

    assert result["correctness_percent"] == 100
    assert result["feasible_windows_percent"] == 100


def test_static_tmr_overload():

    result = run_experiment(
        "STATIC_TMR", 0, 42, 1
    )

    assert result["mean_cpu_percent"] == 195
    assert result["feasible_windows_percent"] == 0


def test_adaptive_resource_budget():

    result = run_experiment(
        "ASTRAHEAL", 0, 42, 1
    )

    assert result["mean_cpu_percent"] <= 95
    assert result["mean_memory_bytes"] <= 2048
    assert result["mean_energy_units"] <= 100
    assert result["feasible_windows_percent"] == 100
