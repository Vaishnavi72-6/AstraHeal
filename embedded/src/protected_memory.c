#include "protected_memory.h"
#include <string.h>

void ah_memory_init(AH_Memory *memory)
{
    memset(memory, 0, sizeof(*memory));
}

bool ah_memory_write(
    AH_Memory *memory,
    size_t address,
    uint32_t value
)
{
    if (address >= AH_MEMORY_WORDS)
        return false;

    memory->words[address] =
        ah_ecc_encode(value);

    memory->writes++;

    return true;
}

bool ah_memory_read(
    AH_Memory *memory,
    size_t address,
    uint32_t *value
)
{
    if (address >= AH_MEMORY_WORDS || value == NULL)
        return false;

    memory->reads++;

    AH_ECC_Result result =
        ah_ecc_decode(memory->words[address]);

    if (result.status == AH_ECC_UNCORRECTABLE) {

        memory->uncorrectable++;

        return false;
    }

    if (result.status == AH_ECC_CORRECTED) {

        memory->corrected++;

        memory->words[address] =
            result.corrected_code;
    }

    *value = result.data;

    return true;
}

bool ah_memory_inject(
    AH_Memory *memory,
    size_t address,
    unsigned bit
)
{
    if (address >= AH_MEMORY_WORDS || bit >= 39)
        return false;

    memory->words[address] ^=
        UINT64_C(1) << bit;

    memory->injected_bits++;

    return true;
}
