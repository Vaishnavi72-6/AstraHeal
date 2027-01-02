#include "ahv2_selector.h"
#include "ahv2_policy_table.h"

#include <stddef.h>

_Static_assert(
    AHV2_TASKS == AHV2_TASK_COUNT,
    "Task count mismatch"
);

bool ahv2_select(
    const uint8_t probabilities[AHV2_TASKS],
    uint8_t mandatory_mask,
    AHV2_Selection *result
)
{
    if (probabilities == NULL || result == NULL)
        return false;

    if ((mandatory_mask >> AHV2_TASKS) != 0)
        return false;

    for (unsigned i = 0; i < AHV2_TASKS; i++) {
        if (probabilities[i] > 100)
            return false;
    }

    bool found = false;

    for (unsigned k = 0; k < AHV2_POLICY_COUNT; k++) {

        const AHV2_PolicyEntry *policy =
            &ahv2_policies[k];

        uint64_t loss = 0;
        bool allowed = true;

        for (unsigned i = 0; i < AHV2_TASKS; i++) {

            uint8_t mode = policy->mode[i];

            if ((mandatory_mask & (1u << i))
                && mode == AHV2_NONE) {

                allowed = false;
                break;
            }

            loss +=
                (uint64_t)ahv2_loss[
                    probabilities[i]
                ][mode]
                * ahv2_task_weights[i];
        }

        if (!allowed)
            continue;

        bool better =
            !found
            || loss < result->scaled_loss
            || (
                loss == result->scaled_loss
                && policy->cpu_ticks
                   < result->cpu_ticks
            )
            || (
                loss == result->scaled_loss
                && policy->cpu_ticks
                   == result->cpu_ticks
                && policy->memory_bytes
                   < result->memory_bytes
            );

        if (better) {

            found = true;

            for (unsigned i = 0; i < AHV2_TASKS; i++)
                result->mode[i] = policy->mode[i];

            result->cpu_ticks = policy->cpu_ticks;
            result->memory_bytes = policy->memory_bytes;
            result->scaled_loss = loss;
        }
    }

    return found;
}
