from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class RedundancyResult:
    output: int | None
    status: str
    faulty_replicas: tuple[int, ...]


class Redundancy:

    @staticmethod
    def dmr(a, b):
        if a == b:
            return RedundancyResult(
                a, "AGREEMENT", ()
            )

        return RedundancyResult(
            None, "MISMATCH", ()
        )

    @staticmethod
    def tmr(a, b, c):
        values = (a, b, c)

        winner, count = Counter(
            values
        ).most_common(1)[0]

        if count == 3:
            return RedundancyResult(
                winner, "AGREEMENT", ()
            )

        if count == 2:
            disagreeing = tuple(
                i for i, value in enumerate(values)
                if value != winner
            )

            return RedundancyResult(
                winner,
                "MAJORITY_RECOVERY",
                disagreeing
            )

        return RedundancyResult(
            None, "NO_MAJORITY", ()
        )
