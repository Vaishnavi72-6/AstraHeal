#include "controller.h"
#include <string.h>

AH_Protection ah_select_protection(
    uint8_t criticality,
    uint8_t faults
)
{
    unsigned score =
        2u * criticality
        + (faults > 10 ? 10 : faults);

    if (score >= 12)
        return AH_PROTECTION_TMR;

    if (score >= 8)
        return AH_PROTECTION_DMR;

    if (score >= 4)
        return AH_PROTECTION_CHECKPOINT;

    return AH_PROTECTION_NONE;
}

void ah_controller_init(AH_Controller *controller)
{
    memset(controller, 0, sizeof(*controller));

    const uint8_t criticality[] = {
        4, 4, 3, 3, 2, 1
    };

    const uint32_t timeouts[] = {
        60, 150, 300, 300, 600, 1500
    };

    controller->mode = AH_NORMAL;

    for (unsigned i = 0; i < AH_TASK_COUNT; i++) {

        AH_TaskHealth *task = &controller->tasks[i];

        task->criticality = criticality[i];

        task->protection =
            ah_select_protection(criticality[i], 0);

        ah_watchdog_init(
            &task->watchdog,
            timeouts[i],
            0
        );
    }
}

void ah_controller_update(
    AH_Controller *controller,
    unsigned index,
    bool detected,
    bool success
)
{
    if (index >= AH_TASK_COUNT)
        return;

    AH_TaskHealth *task =
        &controller->tasks[index];

    task->executions++;

    if (detected) {

        task->detected_faults++;
        controller->total_faults++;

        if (task->recent_faults <= 8)
            task->recent_faults += 2;
        else
            task->recent_faults = 10;

        if (success) {

            task->recoveries++;
            controller->total_recoveries++;
        }

    } else if (task->recent_faults > 0) {

        task->recent_faults--;
    }

    if (!success) {

        task->failures++;
        controller->total_failures++;

        if (task->criticality == 4) {

            controller->mode = AH_SAFE_MODE;

        } else if (controller->mode != AH_SAFE_MODE) {

            controller->mode = AH_DEGRADED;
        }
    }

    task->protection = ah_select_protection(
        task->criticality,
        task->recent_faults
    );
}

bool ah_task_allowed(
    const AH_Controller *controller,
    unsigned index
)
{
    if (index >= AH_TASK_COUNT)
        return false;

    if (controller->mode == AH_SAFE_MODE)
        return controller->tasks[index].criticality == 4;

    return true;
}

const char *ah_protection_name(AH_Protection mode)
{
    switch (mode) {

        case AH_PROTECTION_NONE:
            return "NONE";

        case AH_PROTECTION_CHECKPOINT:
            return "CHECKPOINT";

        case AH_PROTECTION_DMR:
            return "DMR";

        case AH_PROTECTION_TMR:
            return "TMR";

        default:
            return "UNKNOWN";
    }
}
