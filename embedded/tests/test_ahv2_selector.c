#include "ahv2_selector.h"

#include <assert.h>
#include <stdio.h>

int main(void)
{
    AHV2_Selection result;

    uint8_t zero[AHV2_TASKS] = {
        0, 0, 0, 0, 0, 0
    };

    assert(ahv2_select(zero, 0, &result));

    for (unsigned i = 0; i < AHV2_TASKS; i++)
        assert(result.mode[i] == AHV2_NONE);

    assert(result.cpu_ticks == 650);

    uint8_t hotspot[AHV2_TASKS] = {
        1, 1, 30, 1, 1, 1
    };

    assert(ahv2_select(hotspot, 0, &result));
    assert(result.mode[2] == AHV2_TMR);
    assert(result.cpu_ticks <= 950);
    assert(result.memory_bytes <= 2048);

    printf("Thermal hotspot protection: %u\n",
           (unsigned)result.mode[2]);

    // Require protection for the first two tasks.
    assert(ahv2_select(hotspot, 3, &result));

    assert(result.mode[0] != AHV2_NONE);
    assert(result.mode[1] != AHV2_NONE);
    assert(result.cpu_ticks <= 950);

    // Protecting every task is infeasible.
    assert(!ahv2_select(hotspot, 63, &result));

    uint8_t invalid[AHV2_TASKS] = {
        101, 0, 0, 0, 0, 0
    };

    assert(!ahv2_select(invalid, 0, &result));

    puts("ALL V2 SELECTOR TESTS PASSED");

    return 0;
}
