ARCHITECTURES = [
    "UNPROTECTED",
    "STATIC_CHECKPOINT",
    "STATIC_DMR",
    "STATIC_TMR",
    "FIXED_CRITICALITY",
    "ASTRAHEAL"
]

STATIC_MODES = {
    "UNPROTECTED": "NONE",
    "STATIC_CHECKPOINT": "CHECKPOINT",
    "STATIC_DMR": "DMR",
    "STATIC_TMR": "TMR"
}

def baseline_configuration(architecture, tasks):

    if architecture in STATIC_MODES:

        return {
            task.name: STATIC_MODES[architecture]
            for task in tasks
        }

    if architecture == "FIXED_CRITICALITY":

        modes = {
            1: "NONE",
            2: "CHECKPOINT",
            3: "DMR",
            4: "TMR"
        }

        return {
            task.name: modes[int(task.criticality)]
            for task in tasks
        }

    raise ValueError(
        f"Unknown baseline: {architecture}"
    )
