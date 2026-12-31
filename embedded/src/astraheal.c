#include "astraheal.h"
#include <string.h>

uint32_t ah_crc32(
    const void *data,
    size_t length
) {
    const uint8_t *bytes = data;
    uint32_t crc = 0xFFFFFFFFu;

    for (size_t i = 0; i < length; i++) {

        crc ^= bytes[i];

        for (int bit = 0; bit < 8; bit++) {

            if (crc & 1u) {
                crc = (crc >> 1)
                    ^ 0xEDB88320u;
            } else {
                crc >>= 1;
            }
        }
    }

    return crc ^ 0xFFFFFFFFu;
}


uint32_t ah_inject_bit(
    uint32_t value,
    uint8_t bit
) {
    if (bit >= 32) {
        return value;
    }

    return value ^ (UINT32_C(1) << bit);
}


AH_Result ah_dmr(
    uint32_t a,
    uint32_t b
) {
    if (a == b) {
        return (AH_Result){
            a, AH_AGREEMENT, true
        };
    }

    return (AH_Result){
        0, AH_MISMATCH, false
    };
}


AH_Result ah_tmr(
    uint32_t a,
    uint32_t b,
    uint32_t c
) {
    if (a == b && b == c) {
        return (AH_Result){
            a, AH_AGREEMENT, true
        };
    }

    if (a == b || a == c) {
        return (AH_Result){
            a, AH_MAJORITY_RECOVERY, true
        };
    }

    if (b == c) {
        return (AH_Result){
            b, AH_MAJORITY_RECOVERY, true
        };
    }

    return (AH_Result){
        0, AH_NO_MAJORITY, false
    };
}


void ah_checkpoint_save(
    AH_Checkpoint *checkpoint,
    const uint32_t *state
) {
    memcpy(
        checkpoint->words,
        state,
        sizeof(checkpoint->words)
    );

    checkpoint->checksum = ah_crc32(
        checkpoint->words,
        sizeof(checkpoint->words)
    );

    checkpoint->version++;
    checkpoint->valid = true;
}


bool ah_checkpoint_restore(
    const AH_Checkpoint *checkpoint,
    uint32_t *state
) {
    if (!checkpoint->valid) {
        return false;
    }

    uint32_t actual_crc = ah_crc32(
        checkpoint->words,
        sizeof(checkpoint->words)
    );

    if (actual_crc != checkpoint->checksum) {
        return false;
    }

    memcpy(
        state,
        checkpoint->words,
        sizeof(checkpoint->words)
    );

    return true;
}


void ah_watchdog_init(
    AH_Watchdog *watchdog,
    uint32_t timeout_ms,
    uint32_t now
) {
    watchdog->timeout_ms = timeout_ms;
    watchdog->last_heartbeat = now;
    watchdog->expired = false;
}


void ah_watchdog_heartbeat(
    AH_Watchdog *watchdog,
    uint32_t now
) {
    watchdog->last_heartbeat = now;
    watchdog->expired = false;
}


bool ah_watchdog_check(
    AH_Watchdog *watchdog,
    uint32_t now
) {
    uint32_t elapsed =
        now - watchdog->last_heartbeat;

    if (!watchdog->expired &&
        elapsed >= watchdog->timeout_ms) {

        watchdog->expired = true;

        return true;
    }

    return false;
}
