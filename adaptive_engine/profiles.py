from dataclasses import dataclass
from enum import IntEnum


class ProtectionMode(IntEnum):
    NONE = 0
    CHECKPOINT = 1
    DMR = 2
    TMR = 3


@dataclass(frozen=True)
class ProtectionProfile:
    mode: ProtectionMode
    cpu_percent: int
    memory_bytes: int
    energy_percent: int
    score: int


PROFILES = {
    ProtectionMode.NONE:
        ProtectionProfile(
            ProtectionMode.NONE,
            100, 0, 100, 0
        ),

    ProtectionMode.CHECKPOINT:
        ProtectionProfile(
            ProtectionMode.CHECKPOINT,
            120, 256, 115, 35
        ),

    ProtectionMode.DMR:
        ProtectionProfile(
            ProtectionMode.DMR,
            200, 512, 200, 65
        ),

    ProtectionMode.TMR:
        ProtectionProfile(
            ProtectionMode.TMR,
            300, 768, 300, 95
        )
}


def execution_cost(task, mode):
    profile = PROFILES[mode]

    return (
        task.execution_time
        * profile.cpu_percent + 99
    ) // 100
