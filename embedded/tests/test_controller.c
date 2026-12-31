#include <assert.h>
#include <stdio.h>
#include "controller.h"

int main(void)
{
    AH_Controller controller;

    ah_controller_init(&controller);

    assert(controller.mode == AH_NORMAL);

    assert(
        controller.tasks[0].protection
        == AH_PROTECTION_DMR
    );

    assert(
        controller.tasks[5].protection
        == AH_PROTECTION_NONE
    );

    ah_controller_update(
        &controller, 0, true, true
    );

    ah_controller_update(
        &controller, 0, true, true
    );

    assert(
        controller.tasks[0].protection
        == AH_PROTECTION_TMR
    );

    assert(controller.total_recoveries == 2);

    for (unsigned i = 0; i < 10; i++) {

        ah_controller_update(
            &controller, 0, false, true
        );
    }

    assert(
        controller.tasks[0].protection
        == AH_PROTECTION_DMR
    );

    ah_controller_update(
        &controller, 4, true, false
    );

    assert(controller.mode == AH_DEGRADED);

    ah_controller_update(
        &controller, 0, true, false
    );

    assert(controller.mode == AH_SAFE_MODE);

    assert(ah_task_allowed(&controller, 0));
    assert(ah_task_allowed(&controller, 1));

    for (unsigned i = 2; i < 6; i++) {
        assert(!ah_task_allowed(&controller, i));
    }

    ah_controller_update(
        &controller, 0, false, true
    );

    assert(controller.mode == AH_SAFE_MODE);

    assert(!ah_task_allowed(&controller, 6));

    printf("Adaptive protection: PASSED\n");
    printf("Protection decay: PASSED\n");
    printf("Degraded mode: PASSED\n");
    printf("Safe-mode enforcement: PASSED\n");
    printf("Safe-mode persistence: PASSED\n");
    printf("ALL CONTROLLER TESTS PASSED\n");

    return 0;
}
