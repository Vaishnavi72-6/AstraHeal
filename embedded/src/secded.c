#include "secded.h"
#include <stdbool.h>

static bool is_parity_position(unsigned position)
{
    return position != 0 &&
           (position & (position - 1)) == 0;
}

static unsigned parity64(uint64_t value)
{
    unsigned parity = 0;

    while (value != 0) {
        parity ^= 1u;
        value &= value - 1;
    }

    return parity;
}

uint64_t ah_ecc_encode(uint32_t data)
{
    uint64_t code = 0;
    unsigned data_bit = 0;

    for (unsigned pos = 1; pos <= 38; pos++) {

        if (is_parity_position(pos))
            continue;

        if ((data >> data_bit) & 1u) {
            code |= UINT64_C(1) << (pos - 1);
        }

        data_bit++;
    }

    for (unsigned p = 1; p <= 32; p <<= 1) {

        unsigned parity = 0;

        for (unsigned pos = 1; pos <= 38; pos++) {

            if (pos & p) {
                parity ^= (code >> (pos - 1)) & 1u;
            }
        }

        if (parity) {
            code |= UINT64_C(1) << (p - 1);
        }
    }

    if (parity64(code)) {
        code |= UINT64_C(1) << 38;
    }

    return code;
}

AH_ECC_Result ah_ecc_decode(uint64_t code)
{
    AH_ECC_Result result = {
        0, code, AH_ECC_CLEAN, 0
    };

    if (code >> 39) {
        result.status = AH_ECC_UNCORRECTABLE;
        return result;
    }

    unsigned syndrome = 0;

    for (unsigned p = 1; p <= 32; p <<= 1) {

        unsigned parity = 0;

        for (unsigned pos = 1; pos <= 38; pos++) {

            if (pos & p) {
                parity ^= (code >> (pos - 1)) & 1u;
            }
        }

        if (parity)
            syndrome |= p;
    }

    result.syndrome = syndrome;

    unsigned overall = parity64(code);

    if (syndrome != 0 && overall == 1) {

        if (syndrome > 38) {
            result.status = AH_ECC_UNCORRECTABLE;
            return result;
        }

        code ^= UINT64_C(1) << (syndrome - 1);
        result.status = AH_ECC_CORRECTED;

    } else if (syndrome == 0 && overall == 1) {

        code ^= UINT64_C(1) << 38;
        result.status = AH_ECC_CORRECTED;

    } else if (syndrome != 0 && overall == 0) {

        result.status = AH_ECC_UNCORRECTABLE;
        return result;
    }

    unsigned data_bit = 0;

    for (unsigned pos = 1; pos <= 38; pos++) {

        if (is_parity_position(pos))
            continue;

        if ((code >> (pos - 1)) & 1u) {
            result.data |= UINT32_C(1) << data_bit;
        }

        data_bit++;
    }

    result.corrected_code = code;

    return result;
}
