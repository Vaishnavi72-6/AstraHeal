import pytest

from core.workload import spacecraft_workload

from core.task import Task, Criticality

from adaptive_engine.risk import RiskEstimator

from adaptive_engine.optimizer import (
    AdaptiveOptimizer,
    ResourceBudget
)

from adaptive_engine.profiles import (
    ProtectionMode,
    execution_cost
)


def test_initial_risk():
    risk = RiskEstimator()

    assert risk.weight("CPU") == 1


def test_risk_increase():
    risk = RiskEstimator(alpha=0.3)

    risk.update("CPU", 15)

    assert risk.weight("CPU") > 1


def test_risk_decay():
    risk = RiskEstimator(alpha=0.3)

    risk.update("CPU", 15)

    before = risk.estimates["CPU"]

    risk.update("CPU", 0)

    assert risk.estimates["CPU"] < before


def test_invalid_alpha():
    with pytest.raises(ValueError):
        RiskEstimator(alpha=0)


def test_execution_cost():
    task = Task(
        "CPU", Criticality.CRITICAL,
        20, 4, 20
    )

    assert execution_cost(
        task, ProtectionMode.TMR
    ) == 12


def test_resource_constraints():
    optimizer = AdaptiveOptimizer(
        spacecraft_workload(),
        ResourceBudget(95, 2048, 100)
    )

    result = optimizer.optimize()

    assert result["status"] == "OPTIMAL"
    assert result["cpu_percent"] <= 95
    assert result["memory_bytes"] <= 2048
    assert result["energy_units"] <= 100
    assert result["deadline_misses"] == 0


def test_infeasible_cpu_budget():
    optimizer = AdaptiveOptimizer(
        spacecraft_workload(),
        ResourceBudget(50, 2048, 100)
    )

    result = optimizer.optimize()

    assert result["status"] == "INFEASIBLE"


def test_zero_memory_budget():
    optimizer = AdaptiveOptimizer(
        spacecraft_workload(),
        ResourceBudget(95, 0, 100)
    )

    result = optimizer.optimize()

    assert result["status"] == "OPTIMAL"

    assert all(
        mode == "NONE"
        for mode in result[
            "configuration"
        ].values()
    )


def test_risk_changes_configuration():
    tasks = [
        Task("A", Criticality.CRITICAL,
             10, 4, 10),

        Task("B", Criticality.CRITICAL,
             10, 4, 10)
    ]

    optimizer = AdaptiveOptimizer(
        tasks,
        ResourceBudget(90, 256, 100)
    )

    result_a = optimizer.optimize(
        {"A": 10, "B": 1}
    )

    result_b = optimizer.optimize(
        {"A": 1, "B": 10}
    )

    assert result_a["configuration"]["A"] == "CHECKPOINT"
    assert result_b["configuration"]["B"] == "CHECKPOINT"


def test_deadline_constraint():
    tasks = [
        Task("CPU", Criticality.CRITICAL,
             20, 4, 5)
    ]

    optimizer = AdaptiveOptimizer(
        tasks,
        ResourceBudget(100, 4096, 300)
    )

    result = optimizer.optimize()

    assert result["configuration"]["CPU"] in (
        "NONE", "CHECKPOINT"
    )


def test_invalid_budget():
    with pytest.raises(ValueError):
        ResourceBudget(cpu_percent=150)


def test_scheduler_rejection():
    tasks = [
        Task("Critical", Criticality.CRITICAL,
             10, 4, 10),

        Task("Low", Criticality.LOW,
             10, 1, 5)
    ]

    optimizer = AdaptiveOptimizer(
        tasks,
        ResourceBudget(100, 4096, 300)
    )

    result = optimizer.optimize()

    assert result["status"] == "OPTIMAL"
    assert result["deadline_misses"] == 0
    assert result["rejected_configurations"] > 0
