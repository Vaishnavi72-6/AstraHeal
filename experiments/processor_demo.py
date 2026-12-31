from core.processor import Processor

cpu = Processor()

print("===== ASTRAHEAL VIRTUAL PROCESSOR =====")

cpu.write_register(0, 100)
cpu.write_register(1, 50)

result = cpu.execute("ADD", 2, 0, 1)

print("R0:", cpu.read_register(0))
print("R1:", cpu.read_register(1))
print("R2:", result)
print("Program counter:", cpu.pc)
print("CPU cycles:", cpu.cycles)

checkpoint = cpu.snapshot()

print("\n===== RADIATION FAULT INJECTION =====")

cpu.inject_bit_flip(2, 5)

print("Expected R2:", result)
print("Corrupted R2:", cpu.read_register(2))
print("Error:", cpu.read_register(2) - result)

print("\n===== CHECKPOINT RECOVERY =====")

cpu.restore(checkpoint)

print("Recovered R2:", cpu.read_register(2))
print("Recovery successful:",
      cpu.read_register(2) == result)
