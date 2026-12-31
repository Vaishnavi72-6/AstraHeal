from fault_detection.ecc import SECDED


class UncorrectableMemoryError(Exception):
    pass


class Memory:
    WORD_BYTES = 4

    def __init__(self, size_bytes=65536):
        if size_bytes <= 0 or size_bytes % 4:
            raise ValueError("Invalid memory size")

        self.size_bytes = size_bytes
        self.word_count = size_bytes // self.WORD_BYTES

        self.storage = [
            SECDED.encode(0)
        ] * self.word_count

        self.stats = {
            "reads": 0,
            "writes": 0,
            "corrected": 0,
            "uncorrectable": 0,
            "injected_bits": 0
        }

    def validate_address(self, address):
        if not 0 <= address < self.size_bytes:
            raise IndexError("Address out of bounds")

        if address % self.WORD_BYTES != 0:
            raise ValueError("Unaligned memory address")

        return address // self.WORD_BYTES

    def write(self, address, value):
        index = self.validate_address(address)

        self.storage[index] = SECDED.encode(value)
        self.stats["writes"] += 1

    def read(self, address):
        index = self.validate_address(address)

        self.stats["reads"] += 1

        data, status, corrected_code = SECDED.decode(
            self.storage[index]
        )

        if status == "CORRECTED":
            self.stats["corrected"] += 1

            # Automatic memory scrubbing
            self.storage[index] = corrected_code

        elif status == "UNCORRECTABLE":
            self.stats["uncorrectable"] += 1

            raise UncorrectableMemoryError(
                f"Uncorrectable error at {address:#06x}"
            )

        return data

    def inject_bit_flip(self, address, bit):
        index = self.validate_address(address)

        if not 0 <= bit < SECDED.CODE_BITS:
            raise ValueError("Invalid bit position")

        self.storage[index] ^= 1 << bit
        self.stats["injected_bits"] += 1

    def get_statistics(self):
        return self.stats.copy()
