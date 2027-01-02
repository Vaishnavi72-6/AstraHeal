from dataclasses import replace
from math import lcm

from core.scheduler import Scheduler


# Mode: (maximum executions, modelled memory bytes)
MODES = {
    "NONE": (1, 0),
    "DMR": (2, 512),
    "TMR": (3, 768),
    "DMR_RETRY": (4, 512)
}


def reserved_cost(task, mode):

    if mode not in MODES:
        raise ValueError("Unsupported mode")

    return task.execution_time * MODES[mode][0]


def evaluate_recovery_budget(
    tasks,
    configuration,
    cpu_budget=95,
    memory_budget=2048,
    energy_budget=100
):

    tasks = list(tasks)

    if not tasks:
        raise ValueError("Empty task list")

    if len({t.name for t in tasks}) != len(tasks):
        raise ValueError("Duplicate task names")

    horizon = lcm(*(t.period for t in tasks))

    if horizon > 100000:
        raise ValueError("Hyperperiod too large")

    cpu_time = 0
    memory = 0
    energy = 0

    protected_tasks = []
    individually_feasible = True

    for task in tasks:

        mode = configuration[task.name]
        cost = reserved_cost(task, mode)
        releases = horizon // task.period

        cpu_time += cost * releases
        memory += MODES[mode][1]
        energy += cost * releases * 100

        if cost > task.deadline:
            individually_feasible = False
        else:
            protected_tasks.append(
                replace(task, execution_time=cost)
            )

    cpu_percent = 100 * cpu_time / horizon
    energy_units = energy / horizon

    deadline_misses = None

    if individually_feasible:

        schedule = Scheduler(
            protected_tasks,
            policy="criticality"
        ).run(horizon)

        deadline_misses = sum(
            stats["missed"]
            for stats in schedule["tasks"].values()
        )

    feasible = (
        individually_feasible
        and cpu_time * 100 <= cpu_budget * horizon
        and memory <= memory_budget
        and energy <= energy_budget * horizon
        and deadline_misses == 0
    )

    return {
        "cpu_percent": cpu_percent,
        "memory_bytes": memory,
        "energy_units": energy_units,
        "deadline_misses": deadline_misses,
        "feasible": feasible,
        "hyperperiod_ms": horizon
    }
