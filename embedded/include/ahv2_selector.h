#ifndef AHV2_SELECTOR_H
#define AHV2_SELECTOR_H

#include <stdint.h>
#include <stdbool.h>

#define AHV2_TASKS 6

typedef enum {
    AHV2_NONE = 0,
    AHV2_DMR = 1,
    AHV2_TMR = 2,
    AHV2_DMR_RETRY = 3
} AHV2_Mode;

typedef struct {
    uint8_t mode[AHV2_TASKS];
    uint16_t cpu_ticks;
    uint16_t memory_bytes;
    uint64_t scaled_loss;
} AHV2_Selection;

bool ahv2_select(
    const uint8_t probabilities[AHV2_TASKS],
    uint8_t mandatory_mask,
    AHV2_Selection *result
);

#endif
