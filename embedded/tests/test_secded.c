#include <stdio.h>
#include <stdint.h>
#include <assert.h>
#include "secded.h"

int main(void)
{
    const uint32_t patterns[] = {
        0x00000000u,
        0xFFFFFFFFu,
        0xAAAAAAAAu,
        0x55555555u,
        0x12345678u,
        0xDEADBEEFu
    };

    unsigned clean_tests = 0;
    unsigned single_tests = 0;
    unsigned double_tests = 0;

    for (unsigned k = 0; k < 6; k++) {

        uint32_t data = patterns[k];

        uint64_t encoded = ah_ecc_encode(data);

        AH_ECC_Result clean =
            ah_ecc_decode(encoded);

        assert(clean.status == AH_ECC_CLEAN);
        assert(clean.data == data);

        clean_tests++;

        for (unsigned i = 0; i < 39; i++) {

            uint64_t corrupted =
                encoded ^ (UINT64_C(1) << i);

            AH_ECC_Result result =
                ah_ecc_decode(corrupted);

            assert(result.status == AH_ECC_CORRECTED);
            assert(result.data == data);
            assert(result.corrected_code == encoded);

            single_tests++;
        }

        for (unsigned i = 0; i < 39; i++) {

            for (unsigned j = i + 1; j < 39; j++) {

                uint64_t corrupted =
                    encoded
                    ^ (UINT64_C(1) << i)
                    ^ (UINT64_C(1) << j);

                AH_ECC_Result result =
                    ah_ecc_decode(corrupted);

                assert(
                    result.status ==
                    AH_ECC_UNCORRECTABLE
                );

                double_tests++;
            }
        }
    }

    printf("===== NATIVE SECDED VALIDATION =====\n");

    printf("Clean codewords: %u PASSED\n", clean_tests);

    printf("Single-bit faults: %u CORRECTED\n",
           single_tests);

    printf("Double-bit faults: %u DETECTED\n",
           double_tests);

    printf("Total test cases: %u\n",
           clean_tests + single_tests + double_tests);

    printf("ALL SECDED TESTS PASSED\n");

    return 0;
}
