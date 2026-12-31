import pytest

from core.task import Task, Criticality
from core.scheduler import Scheduler
from core.workload import spacecraft_workload


def test_nominal_workload():
    scheduler = Scheduler(spacecraft_workload())
    result = scheduler.run(1000)

    assert result["cpu_utilization"] == pytest.approx(0.65)

    assert sum(
        s["completed"] for s in result["tasks"].values()
    ) == 97

    assert sum(
        s["missed"] for s in result["tasks"].values()
    ) == 0


def test_criticality_priority():
    tasks = [
        Task("Low", Criticality.LOW, 10, 2, 10),
        Task("Critical", Criticality.CRITICAL, 10, 2, 10)
    ]

    scheduler = Scheduler(tasks)
    scheduler.run(10)

    assert scheduler.timeline[0] == (0, "Critical")


def test_preemption():
    tasks = [
        Task("Critical", Criticality.CRITICAL, 5, 1, 5),
        Task("Low", Criticality.LOW, 20, 8, 20)
    ]

    scheduler = Scheduler(tasks)
    result = scheduler.run(20)

    assert result["preemptions"] > 0


def test_overload_protection():
    tasks = [
        Task("Critical", Criticality.CRITICAL, 10, 8, 10),
        Task("Low", Criticality.LOW, 10, 8, 10)
    ]

    scheduler = Scheduler(tasks)
    result = scheduler.run(100)

    assert result["tasks"]["Critical"]["missed"] == 0
    assert result["tasks"]["Low"]["missed"] == 10


def test_edf_policy():
    tasks = [
        Task("Critical", Criticality.CRITICAL, 20, 2, 20),
        Task("Low", Criticality.LOW, 10, 2, 5)
    ]

    scheduler = Scheduler(tasks, policy="edf")
    scheduler.run(20)

    assert scheduler.timeline[0] == (0, "Low")


def test_job_accounting():
    scheduler = Scheduler(spacecraft_workload())
    result = scheduler.run(137)

    for stats in result["tasks"].values():
        assert stats["released"] == (
            stats["completed"]
            + stats["missed"]
            + stats["pending"]
        )


def test_invalid_task():
    with pytest.raises(ValueError):
        Task("Invalid", Criticality.LOW, 10, 15, 10)
