#ifndef ASTRAHEAL_SECDED_H
#define ASTRAHEAL_SECDED_H

#include <stdint.h>

#define AH_ECC_DATA_BITS 32
#define AH_ECC_CODE_BITS 39

typedef enum {
    AH_ECC_CLEAN,
    AH_ECC_CORRECTED,
    AH_ECC_UNCORRECTABLE
} AH_ECC_Status;

typedef struct {
    uint32_t data;
    uint64_t corrected_code;
    AH_ECC_Status status;
    uint8_t syndrome;
} AH_ECC_Result;

uint64_t ah_ecc_encode(uint32_t data);

AH_ECC_Result ah_ecc_decode(uint64_t code);

#endif
