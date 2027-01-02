from core.workload import spacecraft_workload

from adaptive_engine.optimizer_v2 import (
    RecoveryAwareOptimizer
)

def test_critical_protection():

    tasks = spacecraft_workload()

    critical = {
        task.name for task in tasks
        if int(task.criticality) == 4
    }

    optimizer = RecoveryAwareOptimizer(
        tasks,
        minimum_protected=critical
    )

    result = optimizer.optimize({
        t.name: 0.01 for t in tasks
    })

    assert result["status"] == "OPTIMAL"

    for task in critical:
        assert result["configuration"][task] != "NONE"

    assert result["feasible"]

def test_insufficient_protection_budget():

    tasks = spacecraft_workload()

    optimizer = RecoveryAwareOptimizer(
        tasks,
        cpu_budget=65,
        minimum_protected={
            "Attitude Control",
            "Power Management"
        }
    )

    result = optimizer.optimize({})

    assert result["status"] == "INFEASIBLE"
