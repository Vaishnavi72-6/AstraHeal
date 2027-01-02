import ctypes
import random

from pathlib import Path

from core.workload import spacecraft_workload

from adaptive_engine.optimizer_v2 import (
    RecoveryAwareOptimizer
)

from adaptive_engine.recovery_budget import (
    MODES,
    evaluate_recovery_budget
)


class Selection(ctypes.Structure):

    _fields_ = [
        ("mode", ctypes.c_uint8 * 6),
        ("cpu_ticks", ctypes.c_uint16),
        ("memory_bytes", ctypes.c_uint16),
        ("scaled_loss", ctypes.c_uint64)
    ]


def main():

    path = Path(
        "build-v2/libahv2_selector.so"
    ).resolve()

    library = ctypes.CDLL(str(path))

    select = library.ahv2_select

    select.argtypes = [
        ctypes.POINTER(ctypes.c_uint8),
        ctypes.c_uint8,
        ctypes.POINTER(Selection)
    ]

    select.restype = ctypes.c_bool

    tasks = spacecraft_workload()
    modes = list(MODES)

    cases = []

    for p in (0, 1, 5, 10, 20, 30, 50, 100):
        cases.append([p] * 6)

    for i in range(6):

        probabilities = [1] * 6
        probabilities[i] = 30

        cases.append(probabilities)

    rng = random.Random(42)

    for _ in range(10):

        cases.append([
            rng.randint(0, 100)
            for _ in range(6)
        ])

    verified = 0

    for mask in (0, 3, 63):

        mandatory = {
            task.name
            for i, task in enumerate(tasks)
            if mask & (1 << i)
        }

        optimizer = RecoveryAwareOptimizer(
            tasks,
            minimum_protected=mandatory
        )

        for values in cases:

            probabilities = {
                task.name: value / 100
                for task, value in zip(tasks, values)
            }

            python_result = optimizer.optimize(
                probabilities
            )

            inputs = (ctypes.c_uint8 * 6)(*values)
            c_result = Selection()

            success = select(
                inputs,
                mask,
                ctypes.byref(c_result)
            )

            if python_result["status"] == "INFEASIBLE":

                assert not success

            else:

                assert python_result["status"] == "OPTIMAL"
                assert success

                configuration = {
                    task.name: modes[c_result.mode[i]]
                    for i, task in enumerate(tasks)
                }

                resources = evaluate_recovery_budget(
                    tasks, configuration
                )

                assert resources["feasible"]

                assert all(
                    configuration[name] != "NONE"
                    for name in mandatory
                )

                expected_loss = round(
                    python_result["modelled_loss"]
                    * 1000000
                )

                assert c_result.scaled_loss == expected_loss

                assert c_result.cpu_ticks == round(
                    python_result["cpu_percent"] * 10
                )

                assert (
                    c_result.memory_bytes
                    == python_result["memory_bytes"]
                )

            verified += 1

            print(
                f"PASS {verified}: "
                f"mask={mask}, probabilities={values}"
            )

    print("\nC-PYTHON CROSS-VALIDATION COMPLETE")
    print("Verified cases:", verified)


if __name__ == "__main__":
    main()
