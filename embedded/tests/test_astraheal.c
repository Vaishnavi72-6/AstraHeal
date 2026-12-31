#include <assert.h>
#include <stdio.h>
#include "astraheal.h"

int main(void) {

    assert(
        ah_crc32("123456789", 9)
        == 0xCBF43926u
    );

    assert(
        ah_inject_bit(150, 5) == 182
    );

    assert(
        ah_inject_bit(150, 32) == 150
    );

    assert(
        ah_dmr(100, 100).valid
    );

    assert(
        !ah_dmr(100, 200).valid
    );

    assert(
        ah_tmr(100, 200, 100).output == 100
    );

    assert(
        ah_tmr(200, 100, 100).output == 100
    );

    assert(
        ah_tmr(100, 100, 200).output == 100
    );

    assert(
        !ah_tmr(100, 200, 300).valid
    );

    uint32_t state[16] = {100, 200};

    AH_Checkpoint checkpoint = {0};

    assert(
        !ah_checkpoint_restore(
            &checkpoint, state
        )
    );

    ah_checkpoint_save(
        &checkpoint, state
    );

    state[0] = 999;

    assert(
        ah_checkpoint_restore(
            &checkpoint, state
        )
    );

    assert(state[0] == 100);
    assert(state[1] == 200);

    checkpoint.words[0] ^= 1u;

    assert(
        !ah_checkpoint_restore(
            &checkpoint, state
        )
    );

    AH_Watchdog watchdog;

    ah_watchdog_init(
        &watchdog, 20, 0
    );

    assert(
        !ah_watchdog_check(
            &watchdog, 19
        )
    );

    assert(
        ah_watchdog_check(
            &watchdog, 20
        )
    );

    assert(
        !ah_watchdog_check(
            &watchdog, 21
        )
    );

    ah_watchdog_heartbeat(
        &watchdog, 25
    );

    assert(
        ah_watchdog_check(
            &watchdog, 45
        )
    );

    /* Verify unsigned timer wraparound. */

    ah_watchdog_init(
        &watchdog, 10,
        UINT32_MAX - 4
    );

    assert(
        ah_watchdog_check(
            &watchdog, 5
        )
    );

    printf("All 19 embedded assertions passed.\n");

    return 0;
}
