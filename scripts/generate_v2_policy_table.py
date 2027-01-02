from itertools import product
from math import lcm
from pathlib import Path

from core.workload import spacecraft_workload

from adaptive_engine.recovery_budget import (
    MODES,
    reserved_cost,
    evaluate_recovery_budget
)

from adaptive_engine.reliability import expected_loss


def main():

    tasks = spacecraft_workload()
    modes = list(MODES)

    horizon = lcm(*(t.period for t in tasks))

    entries = []

    for combination in product(
        modes, repeat=len(tasks)
    ):

        configuration = {
            task.name: mode
            for task, mode in zip(tasks, combination)
        }

        cpu_ticks = sum(
            reserved_cost(task, mode)
            * (horizon // task.period)
            for task, mode in zip(tasks, combination)
        )

        memory = sum(
            MODES[mode][1]
            for mode in combination
        )

        if cpu_ticks * 100 > 95 * horizon:
            continue

        if memory > 2048:
            continue

        result = evaluate_recovery_budget(
            tasks, configuration
        )

        if not result["feasible"]:
            continue

        entries.append((
            tuple(modes.index(m) for m in combination),
            cpu_ticks,
            memory
        ))

    assert entries

    lines = [
        "#ifndef AHV2_POLICY_TABLE_H",
        "#define AHV2_POLICY_TABLE_H",
        "",
        "#include <stdint.h>",
        "",
        f"#define AHV2_TASK_COUNT {len(tasks)}",
        f"#define AHV2_MODE_COUNT {len(modes)}",
        f"#define AHV2_POLICY_COUNT {len(entries)}",
        "",
        "typedef struct {",
        "    uint8_t mode[AHV2_TASK_COUNT];",
        "    uint16_t cpu_ticks;",
        "    uint16_t memory_bytes;",
        "} AHV2_PolicyEntry;",
        "",
        "static const AHV2_PolicyEntry",
        "ahv2_policies[AHV2_POLICY_COUNT] = {"
    ]

    for mode_ids, cpu, memory in entries:

        ids = ", ".join(map(str, mode_ids))

        lines.append(
            f"    {{{{{ids}}}, {cpu}, {memory}}},"
        )

    lines.append("};")
    lines.append("")

    weights = [
        int(task.criticality)
        * (horizon // task.period)
        for task in tasks
    ]

    lines.append(
        "static const uint16_t "
        "ahv2_task_weights[AHV2_TASK_COUNT] = {"
    )

    lines.append("    " + ", ".join(map(str, weights)))
    lines.append("};")

    lines.append("")
    lines.append(
        "static const uint32_t "
        "ahv2_loss[101][AHV2_MODE_COUNT] = {"
    )

    for probability_percent in range(101):

        values = [
            round(
                expected_loss(
                    probability_percent / 100,
                    mode
                ) * 1000000
            )

            for mode in modes
        ]

        values = ", ".join(map(str, values))
        lines.append(f"    {{{values}}},")

    lines.extend(["};", "", "#endif", ""])

    path = Path("embedded/include/ahv2_policy_table.h")
    path.write_text("\n".join(lines))

    print("POLICY TABLE GENERATED")
    print("Total candidate configurations:",
          len(modes)**len(tasks))
    print("Feasible configurations:", len(entries))
    print("Mode ordering:", modes)
    print("Hyperperiod:", horizon)
    print("Generated header:", path)


if __name__ == "__main__":
    main()
