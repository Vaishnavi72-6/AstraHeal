import pytest

from core.workload import spacecraft_workload

from adaptive_engine.optimizer_v2 import (
    RecoveryAwareOptimizer
)

from adaptive_engine.active_observation import (
    ActiveObservationController
)


def test_required_observation():

    tasks = spacecraft_workload()[:1]
    task = tasks[0]

    optimizer = RecoveryAwareOptimizer(tasks)

    result = optimizer.optimize(
        {task.name: 0.0},
        required_observation=task.name
    )

    assert result["status"] == "OPTIMAL"
    assert result["configuration"][task.name] != "NONE"
    assert result["feasible"]


def test_stale_observation_probe():

    tasks = spacecraft_workload()[:1]
    task = tasks[0]

    optimizer = RecoveryAwareOptimizer(tasks)
    controller = ActiveObservationController(tasks)

    plan, selected = controller.select_plan(
        optimizer,
        {task.name: 0.0},
        window=1
    )

    assert selected == task.name
    assert plan["feasible"]
    assert plan["configuration"][task.name] != "NONE"


def test_probe_respects_cpu_budget():

    tasks = spacecraft_workload()[:1]
    task = tasks[0]

    optimizer = RecoveryAwareOptimizer(
        tasks,
        cpu_budget=20
    )

    controller = ActiveObservationController(tasks)

    plan, selected = controller.select_plan(
        optimizer,
        {task.name: 0.0},
        window=1
    )

    assert selected is None
    assert plan["feasible"]
    assert plan["configuration"][task.name] == "NONE"


def test_observation_tracking():

    tasks = spacecraft_workload()[:1]
    task = tasks[0]

    controller = ActiveObservationController(tasks)

    controller.record(
        {task.name: "DMR"},
        window=3
    )

    assert controller.last_observed[task.name] == 3

    controller.record(
        {task.name: "NONE"},
        window=4
    )

    assert controller.last_observed[task.name] == 3


def test_unknown_observation_task():

    optimizer = RecoveryAwareOptimizer(
        spacecraft_workload()
    )

    with pytest.raises(ValueError):
        optimizer.optimize(
            {},
            required_observation="UNKNOWN_TASK"
        )
