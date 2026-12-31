from dataclasses import replace
from math import lcm

from core.scheduler import Scheduler

from adaptive_engine.profiles import (
    ProtectionMode,
    PROFILES,
    execution_cost
)


def evaluate_resources(tasks, configuration):

    horizon = lcm(
        *(task.period for task in tasks)
    )

    cpu_time = 0
    memory = 0
    energy = 0

    protected_tasks = []
    individually_infeasible = False

    for task in tasks:

        mode = ProtectionMode[
            configuration[task.name]
        ]

        profile = PROFILES[mode]

        cost = execution_cost(task, mode)

        releases = horizon // task.period

        cpu_time += cost * releases

        memory += profile.memory_bytes

        energy += (
            task.execution_time
            * profile.energy_percent
            * releases
        )

        if cost > task.deadline:

            individually_infeasible = True

        else:

            protected_tasks.append(
                replace(
                    task,
                    execution_time=cost
                )
            )

    cpu_percent = 100 * cpu_time / horizon

    energy_units = energy / horizon

    if individually_infeasible:

        deadline_misses = None

    else:

        schedule = Scheduler(
            protected_tasks,
            policy="criticality"
        ).run(horizon)

        deadline_misses = sum(
            task["missed"]
            for task in schedule["tasks"].values()
        )

    feasible = (
        not individually_infeasible
        and cpu_percent <= 95
        and memory <= 2048
        and energy_units <= 100
        and deadline_misses == 0
    )

    return {
        "cpu_percent": cpu_percent,
        "memory_bytes": memory,
        "energy_units": energy_units,
        "deadline_misses": deadline_misses,
        "feasible": feasible
    }
