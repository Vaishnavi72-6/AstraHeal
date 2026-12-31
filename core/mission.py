import zlib


MASK = 0xFFFFFFFF


def mission_compute(task, cycle):

    if task == "Attitude Control":
        reference = 1000
        measured = 950 + cycle % 100

        output = 8 * (reference - measured)

    elif task == "Power Management":
        generated = 1200 + cycle % 200
        consumed = 850 + cycle % 100

        output = generated - consumed

    elif task == "Thermal Control":
        temperature = 20 + cycle % 40

        output = 5 * (temperature - 25)

    elif task == "Communication":
        packet = f"ASTRAHEAL:{cycle}".encode()

        output = zlib.crc32(packet)

    elif task == "Payload Processing":
        samples = [
            (cycle * 17 + i * 13) % 1024
            for i in range(16)
        ]

        output = sum(samples) // len(samples)

    elif task == "Diagnostic Logging":
        output = zlib.crc32(
            f"HEALTH:{cycle}".encode()
        )

    else:
        raise ValueError("Unknown mission task")

    return output & MASK
