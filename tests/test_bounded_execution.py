import pytest

from benchmarks.bounded_execution import (
    execute_bounded_job,
    maximum_executions
)


@pytest.mark.parametrize(
    "mode, expected",
    [
        ("NONE", 1),
        ("DMR", 4),
        ("TMR", 3)
    ]
)
def test_execution_limits(mode, expected):
    assert maximum_executions(mode) == expected


@pytest.mark.parametrize(
    "mode", ["NONE", "DMR", "TMR"]
)
def test_fault_free_execution(mode):

    result = execute_bounded_job(
        "Attitude Control", 0, mode, 0.0, 42
    )

    assert result.correct
    assert not result.detected
    assert not result.rejected


@pytest.mark.parametrize(
    "mode", ["NONE", "DMR", "TMR"]
)
def test_execution_budget(mode):

    for seed in range(100):

        result = execute_bounded_job(
            "Attitude Control",
            0, mode, 0.5, seed
        )

        assert result.executions <= maximum_executions(mode)


def test_successful_dmr_retry(monkeypatch):

    masks = iter([0, 1, 0, 0])

    monkeypatch.setattr(
        "benchmarks.bounded_execution.fault_mask",
        lambda *args: next(masks)
    )

    result = execute_bounded_job(
        "Attitude Control", 0, "DMR", 0.5, 42
    )

    assert result.correct
    assert result.detected
    assert result.recovered
    assert result.executions == 4


def test_dmr_retry_exhaustion(monkeypatch):

    masks = iter([0, 1, 0, 1])

    monkeypatch.setattr(
        "benchmarks.bounded_execution.fault_mask",
        lambda *args: next(masks)
    )

    result = execute_bounded_job(
        "Attitude Control", 0, "DMR", 0.5, 42
    )

    assert result.rejected
    assert result.executions == 4


def test_unsupported_mode():

    with pytest.raises(ValueError):
        maximum_executions("CHECKPOINT")
