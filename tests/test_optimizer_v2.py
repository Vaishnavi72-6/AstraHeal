import pytest

from itertools import product
from math import lcm

from core.workload import spacecraft_workload

from adaptive_engine.reliability import (
    expected_loss,
    outcome_probabilities
)

from adaptive_engine.optimizer_v2 import (
    RecoveryAwareOptimizer
)

from adaptive_engine.recovery_budget import (
    MODES,
    evaluate_recovery_budget
)


@pytest.mark.parametrize("mode", list(MODES))
@pytest.mark.parametrize(
    "p", [0.0, 0.01, 0.1, 0.5, 1.0]
)
def test_probability_distribution(mode, p):

    outcomes = outcome_probabilities(p, mode)

    assert sum(
        outcomes.values()
    ) == pytest.approx(1.0)

    assert all(
        0 <= value <= 1
        for value in outcomes.values()
    )


def test_fault_free_optimizer():

    tasks = spacecraft_workload()

    optimizer = RecoveryAwareOptimizer(tasks)

    probabilities = {
        t.name: 0.0 for t in tasks
    }

    result = optimizer.optimize(probabilities)

    assert result["status"] == "OPTIMAL"
    assert result["feasible"]

    assert all(
        mode == "NONE"
        for mode in result["configuration"].values()
    )


def test_resource_constraints():

    tasks = spacecraft_workload()
    optimizer = RecoveryAwareOptimizer(tasks)

    result = optimizer.optimize({
        t.name: 0.30 for t in tasks
    })

    assert result["status"] == "OPTIMAL"
    assert result["feasible"]
    assert result["cpu_percent"] <= 95
    assert result["memory_bytes"] <= 2048
    assert result["energy_units"] <= 100
    assert result["deadline_misses"] == 0


def test_infeasible_budget():

    tasks = spacecraft_workload()

    optimizer = RecoveryAwareOptimizer(
        tasks,
        cpu_budget=10
    )

    result = optimizer.optimize({
        t.name: 0.1 for t in tasks
    })

    assert result["status"] == "INFEASIBLE"


def test_optimizer_against_exhaustive_search():

    tasks = spacecraft_workload()[:2]

    probabilities = {
        tasks[0].name: 0.20,
        tasks[1].name: 0.10
    }

    horizon = lcm(*(t.period for t in tasks))
    feasible_losses = []

    for combination in product(
        MODES, repeat=len(tasks)
    ):

        configuration = {
            task.name: mode
            for task, mode in zip(tasks, combination)
        }

        resources = evaluate_recovery_budget(
            tasks, configuration
        )

        if not resources["feasible"]:
            continue

        loss = sum(
            round(
                expected_loss(
                    probabilities[task.name],
                    configuration[task.name]
                ) * 1000000
            )
            * int(task.criticality)
            * (horizon // task.period)
            for task in tasks
        )

        feasible_losses.append(loss)

    assert feasible_losses

    optimizer = RecoveryAwareOptimizer(tasks)
    result = optimizer.optimize(probabilities)

    assert result["status"] == "OPTIMAL"

    assert result["modelled_loss"] == pytest.approx(
        min(feasible_losses) / 1000000
    )
