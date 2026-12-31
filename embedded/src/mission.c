#include "mission.h"

uint32_t ah_mission_compute(
    unsigned task,
    uint32_t cycle
)
{
    switch (task) {

        case 0:
            return (uint32_t)(
                8 * (50 - (int32_t)(cycle % 100))
            );

        case 1:
            return 350 + cycle % 200 - cycle % 100;

        case 2:
            return (uint32_t)(
                5 * ((int32_t)(cycle % 40) - 5)
            );

        case 3:
            return (cycle * 2654435761u) ^ 0xA57A1234u;

        case 4: {
            uint32_t sum = 0;

            for (unsigned i = 0; i < 16; i++) {
                sum += (cycle * 17 + i * 13) % 1024;
            }

            return sum / 16;
        }

        case 5:
            return cycle ^ 0xDEADBEEFu;

        default:
            return 0;
    }
}
