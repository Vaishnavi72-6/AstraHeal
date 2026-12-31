#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <inttypes.h>

#include "FreeRTOS.h"
#include "task.h"
#include "semphr.h"

#include "astraheal.h"
#include "controller.h"
#include "mission.h"

#define STACK_WORDS 4096
#define MISSION_DURATION_MS 3000

static AH_Controller controller;

static StaticTask_t task_blocks[AH_TASK_COUNT];
static StackType_t task_stacks[AH_TASK_COUNT][STACK_WORDS];

static StaticTask_t supervisor_block;
static StackType_t supervisor_stack[STACK_WORDS];

static StaticTask_t idle_block;
static StackType_t idle_stack[configMINIMAL_STACK_SIZE];

static StaticSemaphore_t mutex_buffer;
static SemaphoreHandle_t mutex;

static const char *names[] = {
    "Attitude",
    "Power",
    "Thermal",
    "Communication",
    "Payload",
    "Diagnostics"
};

static const unsigned periods[] = {
    20, 50, 100, 100, 200, 500
};

static const unsigned priorities[] = {
    6, 6, 5, 5, 3, 2
};

static unsigned task_ids[AH_TASK_COUNT];

static uint32_t now_ms(void)
{
    return (uint32_t)(
        xTaskGetTickCount() * portTICK_PERIOD_MS
    );
}

void vApplicationGetIdleTaskMemory(
    StaticTask_t **task,
    StackType_t **stack,
    configSTACK_DEPTH_TYPE *size
)
{
    *task = &idle_block;
    *stack = idle_stack;
    *size = configMINIMAL_STACK_SIZE;
}

static uint32_t replica(
    unsigned id,
    uint32_t cycle,
    unsigned replica_id
)
{
    uint32_t output =
        ah_mission_compute(id, cycle);

    /* Synthetic burst of computational faults. */

    if (cycle % 20 >= 5 &&
        cycle % 20 <= 10 &&
        replica_id == 0) {

        output = ah_inject_bit(output, 5);
    }

    return output;
}

static void mission_task(void *parameter)
{
    unsigned id = *(unsigned *)parameter;

    TickType_t last_wake = xTaskGetTickCount();

    uint32_t cycle = 0;

    for (;;) {

        xSemaphoreTake(mutex, portMAX_DELAY);

        bool allowed =
            ah_task_allowed(&controller, id);

        AH_Protection mode =
            controller.tasks[id].protection;

        xSemaphoreGive(mutex);

        if (!allowed) {

            xTaskDelayUntil(
                &last_wake,
                pdMS_TO_TICKS(periods[id])
            );

            continue;
        }

        bool detected = false;
        bool success = false;

        uint32_t output = 0;

        for (unsigned attempt = 0;
             attempt <= AH_MAX_RETRIES;
             attempt++) {

            uint32_t a = replica(
                id, cycle, attempt * 3
            );

            if (mode == AH_PROTECTION_NONE) {

                output = a;
                success = true;

            } else if (mode == AH_PROTECTION_CHECKPOINT) {

                uint32_t state[16] = {0};
                AH_Checkpoint checkpoint = {0};

                state[0] = ah_mission_compute(id, cycle);

                ah_checkpoint_save(&checkpoint, state);

                state[0] = a;

                if (ah_crc32(state, sizeof(state))
                    != checkpoint.checksum) {

                    detected = true;

                    success = ah_checkpoint_restore(
                        &checkpoint, state
                    );

                } else {

                    success = true;
                }

                output = state[0];

            } else if (mode == AH_PROTECTION_DMR) {

                AH_Result result = ah_dmr(
                    a,
                    replica(id, cycle, attempt * 3 + 1)
                );

                detected |= !result.valid;

                success = result.valid;
                output = result.output;

            } else {

                AH_Result result = ah_tmr(
                    a,
                    replica(id, cycle, attempt * 3 + 1),
                    replica(id, cycle, attempt * 3 + 2)
                );

                detected |=
                    result.status != AH_AGREEMENT;

                success = result.valid;
                output = result.output;
            }

            if (success)
                break;
        }

        xSemaphoreTake(mutex, portMAX_DELAY);

        ah_controller_update(
            &controller, id, detected, success
        );

        ah_watchdog_heartbeat(
            &controller.tasks[id].watchdog,
            now_ms()
        );

        if (detected || !success ||
            mode != controller.tasks[id].protection) {

            printf(
                "[%s] cycle=%" PRIu32
                " mode=%s next=%s output=%" PRIu32
                " status=%s\n",

                names[id],
                cycle,
                ah_protection_name(mode),

                ah_protection_name(
                    controller.tasks[id].protection
                ),

                output,

                !success ? "FAILED" :
                detected ? "RECOVERED" : "NORMAL"
            );
        }

        xSemaphoreGive(mutex);

        cycle++;

        xTaskDelayUntil(
            &last_wake,
            pdMS_TO_TICKS(periods[id])
        );
    }
}

static void supervisor_task(void *parameter)
{
    (void)parameter;

    TickType_t last_wake = xTaskGetTickCount();

    for (;;) {

        xTaskDelayUntil(
            &last_wake,
            pdMS_TO_TICKS(10)
        );

        xSemaphoreTake(mutex, portMAX_DELAY);

        uint32_t now = now_ms();

        for (unsigned i = 0; i < AH_TASK_COUNT; i++) {

            if (!ah_task_allowed(&controller, i))
                continue;

            if (ah_watchdog_check(
                &controller.tasks[i].watchdog,
                now
            )) {

                printf("[WATCHDOG] %s timeout\n", names[i]);

                ah_controller_update(
                    &controller, i, true, false
                );
            }
        }

        if (now >= MISSION_DURATION_MS) {

            printf("\n===== MISSION SUMMARY =====\n");

            for (unsigned i = 0; i < AH_TASK_COUNT; i++) {

                AH_TaskHealth *task = &controller.tasks[i];

                printf(
                    "%s jobs=%" PRIu32
                    " faults=%" PRIu32
                    " recoveries=%" PRIu32
                    " failures=%" PRIu32 "\n",

                    names[i],
                    task->executions,
                    task->detected_faults,
                    task->recoveries,
                    task->failures
                );
            }

            printf("System mode: %d\n", controller.mode);

            printf("Total detected faults: %" PRIu32 "\n",
                   controller.total_faults);

            printf("Total recoveries: %" PRIu32 "\n",
                   controller.total_recoveries);

            printf("Total failures: %" PRIu32 "\n",
                   controller.total_failures);

            printf("===== MISSION COMPLETE =====\n");

            xSemaphoreGive(mutex);

            vTaskEndScheduler();

            for (;;) {
                vTaskDelay(pdMS_TO_TICKS(1000));
            }
        }

        xSemaphoreGive(mutex);
    }
}

int main(void)
{
    printf("===== ASTRAHEAL AUTONOMOUS RTOS =====\n");

    ah_controller_init(&controller);

    mutex = xSemaphoreCreateMutexStatic(&mutex_buffer);

    configASSERT(mutex != NULL);

    for (unsigned i = 0; i < AH_TASK_COUNT; i++) {

        task_ids[i] = i;

        TaskHandle_t handle = xTaskCreateStatic(
            mission_task,
            names[i],
            STACK_WORDS,
            &task_ids[i],
            priorities[i],
            task_stacks[i],
            &task_blocks[i]
        );

        configASSERT(handle != NULL);
    }

    TaskHandle_t supervisor = xTaskCreateStatic(
        supervisor_task,
        "Supervisor",
        STACK_WORDS,
        NULL,
        7,
        supervisor_stack,
        &supervisor_block
    );

    configASSERT(supervisor != NULL);

    vTaskStartScheduler();

    return 0;
}
