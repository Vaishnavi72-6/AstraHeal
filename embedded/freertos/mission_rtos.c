#include <stdio.h>
#include <stdint.h>
#include <inttypes.h>

#include "FreeRTOS.h"
#include "task.h"
#include "semphr.h"

#include "astraheal.h"

static SemaphoreHandle_t console_mutex;

static void attitude_task(void *parameter) {

    (void)parameter;

    TickType_t last_wake = xTaskGetTickCount();

    uint32_t cycle = 0;

    for (;;) {

        uint32_t expected = 150 + cycle;

        uint32_t a = expected;
        uint32_t b = expected;
        uint32_t c = expected;

        if (cycle % 5 == 2) {
            b = ah_inject_bit(b, 5);
        }

        AH_Result result = ah_tmr(a, b, c);

        xSemaphoreTake(
            console_mutex,
            portMAX_DELAY
        );

        printf(
            "[ATTITUDE] Cycle=%" PRIu32
            " Output=%" PRIu32
            " Status=%s\n",
            cycle,
            result.output,
            result.status == AH_MAJORITY_RECOVERY
                ? "RECOVERED" : "NORMAL"
        );

        xSemaphoreGive(console_mutex);

        cycle++;

        xTaskDelayUntil(
            &last_wake,
            pdMS_TO_TICKS(20)
        );
    }
}


static void power_task(void *parameter) {

    (void)parameter;

    TickType_t last_wake = xTaskGetTickCount();

    uint32_t cycle = 0;

    for (;;) {

        uint32_t state[16] = {0};

        state[0] = 350 + cycle;

        AH_Checkpoint checkpoint = {0};

        ah_checkpoint_save(
            &checkpoint,
            state
        );

        if (cycle % 4 == 2) {

            state[0] = ah_inject_bit(
                state[0], 3
            );
        }

        bool recovered = false;

        if (ah_crc32(state, sizeof(state))
            != checkpoint.checksum) {

            recovered = ah_checkpoint_restore(
                &checkpoint,
                state
            );
        }

        xSemaphoreTake(
            console_mutex,
            portMAX_DELAY
        );

        printf(
            "[POWER] Cycle=%" PRIu32
            " Output=%" PRIu32
            " Status=%s\n",
            cycle,
            state[0],
            recovered ? "RECOVERED" : "NORMAL"
        );

        xSemaphoreGive(console_mutex);

        cycle++;

        xTaskDelayUntil(
            &last_wake,
            pdMS_TO_TICKS(50)
        );
    }
}


static void supervisor_task(void *parameter) {

    (void)parameter;

    vTaskDelay(pdMS_TO_TICKS(500));

    xSemaphoreTake(
        console_mutex,
        portMAX_DELAY
    );

    printf(
        "\n===== RTOS MISSION COMPLETED =====\n"
    );

    xSemaphoreGive(console_mutex);

    vTaskEndScheduler();

    for (;;) {
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}


int main(void) {

    printf(
        "===== ASTRAHEAL FREERTOS MISSION =====\n"
    );

    console_mutex = xSemaphoreCreateMutex();

    configASSERT(console_mutex != NULL);

    configASSERT(
        xTaskCreate(
            attitude_task,
            "Attitude",
            4096,
            NULL,
            5,
            NULL
        ) == pdPASS
    );

    configASSERT(
        xTaskCreate(
            power_task,
            "Power",
            4096,
            NULL,
            4,
            NULL
        ) == pdPASS
    );

    configASSERT(
        xTaskCreate(
            supervisor_task,
            "Supervisor",
            4096,
            NULL,
            6,
            NULL
        ) == pdPASS
    );

    vTaskStartScheduler();

    return 0;
}
