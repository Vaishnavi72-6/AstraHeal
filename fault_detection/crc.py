import zlib
import json


class CRCMonitor:
    def __init__(self):
        self.references = {}

    @staticmethod
    def checksum(data):
        return zlib.crc32(data) & 0xFFFFFFFF

    @staticmethod
    def serialize(state):
        return json.dumps(
            state,
            sort_keys=True,
            separators=(",", ":")
        ).encode("utf-8")

    def protect(self, name, data):
        crc = self.checksum(data)
        self.references[name] = crc
        return crc

    def verify(self, name, data):
        if name not in self.references:
            raise KeyError("Unknown protected object")

        return (
            self.checksum(data)
            == self.references[name]
        )

    def protect_state(self, name, state):
        return self.protect(
            name, self.serialize(state)
        )

    def verify_state(self, name, state):
        return self.verify(
            name, self.serialize(state)
        )
