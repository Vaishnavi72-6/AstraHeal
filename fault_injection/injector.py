from fault_injection.models import FaultType


class FaultInjector:
    def __init__(self, processor, memory):
        self.processor = processor
        self.memory = memory
        self.history = []

    def inject(self, event):
        if event.fault_type in (
            FaultType.SEU,
            FaultType.MBU
        ):
            before = self.memory.storage[
                self.memory.validate_address(event.target)
            ]

            for bit in event.bits:
                self.memory.inject_bit_flip(
                    event.target, bit
                )

            after = self.memory.storage[
                self.memory.validate_address(event.target)
            ]

        elif event.fault_type == FaultType.REGISTER_UPSET:
            before = self.processor.read_register(
                event.target
            )

            for bit in event.bits:
                self.processor.inject_bit_flip(
                    event.target, bit
                )

            after = self.processor.read_register(
                event.target
            )

        else:
            raise ValueError(
                "SET requires an active computation"
            )

        record = {
            "event_id": event.event_id,
            "time_ms": event.time_ms,
            "fault_type": event.fault_type.value,
            "target": event.target,
            "bits": event.bits,
            "before": before,
            "after": after
        }

        self.history.append(record)

        return record

    def inject_transient(self, event, output):
        if event.fault_type != FaultType.SET:
            raise ValueError("Expected SET event")

        if not 0 <= output < (1 << 32):
            raise ValueError("Expected 32-bit output")

        corrupted = output

        for bit in event.bits:
            corrupted ^= 1 << bit

        self.history.append({
            "event_id": event.event_id,
            "time_ms": event.time_ms,
            "fault_type": event.fault_type.value,
            "target": event.target,
            "bits": event.bits,
            "before": output,
            "after": corrupted
        })

        return corrupted
