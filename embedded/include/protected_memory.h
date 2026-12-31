#ifndef ASTRAHEAL_PROTECTED_MEMORY_H
#define ASTRAHEAL_PROTECTED_MEMORY_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include "secded.h"

#define AH_MEMORY_WORDS 256

typedef struct {
    uint64_t words[AH_MEMORY_WORDS];

    uint32_t reads;
    uint32_t writes;
    uint32_t corrected;
    uint32_t uncorrectable;
    uint32_t injected_bits;

} AH_Memory;

void ah_memory_init(AH_Memory *memory);

bool ah_memory_write(
    AH_Memory *memory,
    size_t address,
    uint32_t value
);

bool ah_memory_read(
    AH_Memory *memory,
    size_t address,
    uint32_t *value
);

bool ah_memory_inject(
    AH_Memory *memory,
    size_t address,
    unsigned bit
);

#endif
