from core.memory import Memory, UncorrectableMemoryError

memory = Memory()

address = 0x1000
value = 123456789

print("===== ASTRAHEAL ECC MEMORY =====")
print("Logical RAM:", memory.size_bytes, "bytes")
print("Memory words:", memory.word_count)

memory.write(address, value)

print("\n===== NORMAL OPERATION =====")
print("Address:", hex(address))
print("Original data:", memory.read(address))

print("\n===== SINGLE-BIT UPSET =====")

memory.inject_bit_flip(address, 10)

recovered = memory.read(address)

print("Recovered data:", recovered)
print("Recovery successful:", recovered == value)

print("\n===== DOUBLE-BIT UPSET =====")

memory.inject_bit_flip(address, 5)
memory.inject_bit_flip(address, 12)

try:
    memory.read(address)

except UncorrectableMemoryError as error:
    print("FAULT DETECTED:", error)
    print("Corrupted data blocked successfully")

print("\n===== MEMORY STATISTICS =====")

for key, val in memory.get_statistics().items():
    print(f"{key}: {val}")
