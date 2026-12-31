#include <stdio.h>
#include <inttypes.h>
#include "astraheal.h"

int main(void) {

    printf("===== ASTRAHEAL EMBEDDED CORE =====\n");

    uint32_t state[AH_MAX_CHECKPOINT_WORDS] = {0};

    state[0] = 150;

    AH_Checkpoint checkpoint = {0};

    ah_checkpoint_save(
        &checkpoint,
        state
    );

    printf(
        "\nOriginal state: %" PRIu32 "\n",
        state[0]
    );

    state[0] = ah_inject_bit(
        state[0], 5
    );

    printf(
        "Corrupted state: %" PRIu32 "\n",
        state[0]
    );

    bool restored = ah_checkpoint_restore(
        &checkpoint,
        state
    );

    printf(
        "Recovery: %s\n",
        restored ? "SUCCESS" : "FAILED"
    );

    printf(
        "Restored state: %" PRIu32 "\n",
        state[0]
    );

    AH_Result dmr = ah_dmr(150, 182);

    printf(
        "\nDMR mismatch detected: %s\n",
        !dmr.valid ? "YES" : "NO"
    );

    AH_Result tmr = ah_tmr(
        150, 182, 150
    );

    printf(
        "TMR recovered output: %" PRIu32 "\n",
        tmr.output
    );

    AH_Watchdog watchdog;

    ah_watchdog_init(
        &watchdog, 20, 0
    );

    printf(
        "Watchdog timeout: %s\n",
        ah_watchdog_check(&watchdog, 25)
            ? "DETECTED" : "NOT DETECTED"
    );

    printf(
        "\nCheckpoint structure: %zu bytes\n",
        sizeof(AH_Checkpoint)
    );

    printf(
        "Watchdog structure: %zu bytes\n",
        sizeof(AH_Watchdog)
    );

    printf("\nEmbedded demonstration completed.\n");

    return 0;
}
