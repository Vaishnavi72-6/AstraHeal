import json
import zlib
from dataclasses import dataclass
from collections import defaultdict, deque


@dataclass
class Checkpoint:
    component: str
    version: int
    time_ms: float
    payload: bytes
    checksum: int

    def valid(self):
        return (
            zlib.crc32(self.payload) & 0xFFFFFFFF
        ) == self.checksum


class CheckpointManager:
    def __init__(self, max_versions=3):
        if max_versions < 1:
            raise ValueError("Invalid checkpoint limit")

        self.max_versions = max_versions

        self.history = defaultdict(
            lambda: deque(maxlen=max_versions)
        )

        self.versions = defaultdict(int)

    def save(self, component, state, time_ms):
        payload = json.dumps(
            state,
            sort_keys=True,
            separators=(",", ":")
        ).encode("utf-8")

        self.versions[component] += 1

        checkpoint = Checkpoint(
            component=component,
            version=self.versions[component],
            time_ms=time_ms,
            payload=payload,
            checksum=zlib.crc32(payload) & 0xFFFFFFFF
        )

        self.history[component].append(checkpoint)

        return checkpoint

    def latest_valid(self, component):
        for checkpoint in reversed(
            self.history.get(component, [])
        ):
            if checkpoint.valid():
                return checkpoint

        return None

    def restore(self, component):
        checkpoint = self.latest_valid(component)

        if checkpoint is None:
            raise RuntimeError(
                f"No valid checkpoint for {component}"
            )

        return json.loads(checkpoint.payload)

    def storage_bytes(self):
        return sum(
            len(checkpoint.payload) + 4
            for versions in self.history.values()
            for checkpoint in versions
        )
