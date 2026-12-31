from dataclasses import dataclass
from enum import IntEnum


class Criticality(IntEnum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass(frozen=True)
class Task:
    name: str
    criticality: Criticality
    period: int
    execution_time: int
    deadline: int

    def __post_init__(self):
        if not (
            0 < self.execution_time
            <= self.deadline
            <= self.period
        ):
            raise ValueError("Invalid task timing")

    @property
    def utilization(self):
        return self.execution_time / self.period


@dataclass
class Job:
    task: Task
    job_id: int
    release_time: int
    absolute_deadline: int
    remaining_time: int
