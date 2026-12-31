#ifndef ASTRAHEAL_CONTROLLER_H
#define ASTRAHEAL_CONTROLLER_H

#include "astraheal.h"

#define AH_TASK_COUNT 6
#define AH_MAX_RETRIES 2

typedef enum {
    AH_PROTECTION_NONE,
    AH_PROTECTION_CHECKPOINT,
    AH_PROTECTION_DMR,
    AH_PROTECTION_TMR
} AH_Protection;

typedef struct {
    uint8_t criticality;
    uint8_t recent_faults;

    uint32_t executions;
    uint32_t detected_faults;
    uint32_t recoveries;
    uint32_t failures;

    AH_Protection protection;
    AH_Watchdog watchdog;

} AH_TaskHealth;

typedef struct {
    AH_TaskHealth tasks[AH_TASK_COUNT];
    AH_SystemMode mode;

    uint32_t total_faults;
    uint32_t total_recoveries;
    uint32_t total_failures;

} AH_Controller;

void ah_controller_init(AH_Controller *controller);

AH_Protection ah_select_protection(
    uint8_t criticality,
    uint8_t faults
);

void ah_controller_update(
    AH_Controller *controller,
    unsigned task,
    bool detected,
    bool success
);

bool ah_task_allowed(
    const AH_Controller *controller,
    unsigned task
);

const char *ah_protection_name(AH_Protection mode);

#endif
