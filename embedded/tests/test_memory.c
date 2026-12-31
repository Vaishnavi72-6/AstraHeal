#include <stdio.h>
#include <assert.h>
#include "protected_memory.h"

static AH_Memory memory;

int main(void)
{
    ah_memory_init(&memory);

    uint32_t output = 0;

    assert(ah_memory_write(&memory, 0, 123456));

    assert(ah_memory_inject(&memory, 0, 10));

    assert(ah_memory_read(&memory, 0, &output));

    assert(output == 123456);
    assert(memory.corrected == 1);

    printf("Single-bit error corrected: %u\n",
           output);

    assert(ah_memory_read(&memory, 0, &output));

    assert(memory.corrected == 1);

    printf("Memory scrubbing: PASSED\n");

    assert(ah_memory_inject(&memory, 0, 3));
    assert(ah_memory_inject(&memory, 0, 7));

    assert(!ah_memory_read(&memory, 0, &output));

    assert(memory.uncorrectable == 1);

    printf("Double-bit error detection: PASSED\n");

    assert(!ah_memory_write(&memory, 256, 10));
    assert(!ah_memory_read(&memory, 256, &output));
    assert(!ah_memory_inject(&memory, 0, 39));

    printf("Boundary validation: PASSED\n");

    printf("Protected memory structure: %zu bytes\n",
           sizeof(memory));

    printf("ALL MEMORY TESTS PASSED\n");

    return 0;
}
