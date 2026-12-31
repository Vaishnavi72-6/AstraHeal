from dataclasses import dataclass
from enum import Enum


class FaultType(str, Enum):
    SEU = "SEU"
    MBU = "MBU"
    REGISTER_UPSET = "REGISTER_UPSET"
    SET = "SET"


@dataclass(frozen=True)
class FaultEvent:
    event_id: int
    time_ms: float
    fault_type: FaultType
    target: int
    bits: tuple[int, ...]

    def __post_init__(self):
        if self.event_id < 0 or self.time_ms < 0:
            raise ValueError("Invalid event metadata")

        if self.target < 0:
            raise ValueError("Invalid target")

        if len(set(self.bits)) != len(self.bits):
            raise ValueError("Duplicate bit positions")

        width = (
            39 if self.fault_type in
            (FaultType.SEU, FaultType.MBU)
            else 32
        )

        if any(not 0 <= b < width for b in self.bits):
            raise ValueError("Invalid bit position")

        if self.fault_type == FaultType.MBU:
            if len(self.bits) < 2:
                raise ValueError("MBU requires multiple bits")
        elif len(self.bits) != 1:
            raise ValueError("Expected a single-bit fault")
