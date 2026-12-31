class Processor:
    WORD_SIZE = 32
    REGISTER_COUNT = 16
    MASK = (1 << WORD_SIZE) - 1

    def __init__(self):
        self.registers = [0] * self.REGISTER_COUNT
        self.pc = 0
        self.cycles = 0
        self.zero_flag = False
        self.overflow_flag = False

    def validate_register(self, index):
        if not 0 <= index < self.REGISTER_COUNT:
            raise IndexError("Invalid register index")

    def write_register(self, index, value):
        self.validate_register(index)
        self.registers[index] = value & self.MASK

    def read_register(self, index):
        self.validate_register(index)
        return self.registers[index]

    def execute(self, operation, dest, src1, src2):
        self.validate_register(dest)

        a = self.read_register(src1)
        b = self.read_register(src2)

        if operation == "ADD":
            result = a + b
        elif operation == "SUB":
            result = a - b
        elif operation == "MUL":
            result = a * b
        elif operation == "AND":
            result = a & b
        elif operation == "OR":
            result = a | b
        elif operation == "XOR":
            result = a ^ b
        else:
            raise ValueError("Unsupported instruction")

        self.overflow_flag = not 0 <= result <= self.MASK

        self.write_register(dest, result)
        self.zero_flag = self.registers[dest] == 0

        self.pc = (self.pc + 4) & self.MASK
        self.cycles += 1

        return self.registers[dest]

    def inject_bit_flip(self, register, bit):
        self.validate_register(register)

        if not 0 <= bit < self.WORD_SIZE:
            raise ValueError("Invalid bit position")

        self.registers[register] ^= (1 << bit)

    def snapshot(self):
        return {
            "registers": self.registers.copy(),
            "pc": self.pc,
            "cycles": self.cycles,
            "zero_flag": self.zero_flag,
            "overflow_flag": self.overflow_flag
        }

    def restore(self, state):
        self.registers = state["registers"].copy()
        self.pc = state["pc"]
        self.cycles = state["cycles"]
        self.zero_flag = state["zero_flag"]
        self.overflow_flag = state["overflow_flag"]
