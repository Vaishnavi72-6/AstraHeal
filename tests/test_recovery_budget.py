import pytest

from core.workload import spacecraft_workload
from adaptive_engine.recovery_budget import (
    reserved_cost,
    evaluate_recovery_budget
)


@pytest.mark.parametrize(
    "mode, multiplier",
    [
        ("NONE", 1),
        ("DMR", 2),
        ("TMR", 3),
        ("DMR_RETRY", 4)
    ]
)
def test_reserved_cost(mode, multiplier):

    task = spacecraft_workload()[0]

    assert reserved_cost(task, mode) == (
        multiplier * task.execution_time
    )


def test_unprotected_workload():

    tasks = spacecraft_workload()

    configuration = {
        t.name: "NONE" for t in tasks
    }

    result = evaluate_recovery_budget(
        tasks, configuration
    )

    assert result["cpu_percent"] == pytest.approx(65)
    assert result["feasible"]


def test_redundancy_overload():

    tasks = spacecraft_workload()

    configuration = {
        t.name: "DMR_RETRY" for t in tasks
    }

    result = evaluate_recovery_budget(
        tasks, configuration
    )

    assert result["cpu_percent"] == pytest.approx(260)
    assert not result["feasible"]


def test_memory_constraint():

    tasks = spacecraft_workload()

    configuration = {
        t.name: "NONE" for t in tasks
    }

    configuration[tasks[0].name] = "DMR"

    result = evaluate_recovery_budget(
        tasks,
        configuration,
        memory_budget=0
    )

    assert not result["feasible"]
