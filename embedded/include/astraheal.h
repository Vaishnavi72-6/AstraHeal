#ifndef ASTRAHEAL_H
#define ASTRAHEAL_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#define AH_MAX_CHECKPOINT_WORDS 16

typedef enum {
    AH_AGREEMENT,
    AH_MISMATCH,
    AH_MAJORITY_RECOVERY,
    AH_NO_MAJORITY
} AH_Status;

typedef enum {
    AH_NORMAL,
    AH_DEGRADED,
    AH_SAFE_MODE
} AH_SystemMode;

typedef struct {
    uint32_t output;
    AH_Status status;
    bool valid;
} AH_Result;

typedef struct {
    uint32_t words[AH_MAX_CHECKPOINT_WORDS];
    uint32_t checksum;
    uint32_t version;
    bool valid;
} AH_Checkpoint;

typedef struct {
    uint32_t timeout_ms;
    uint32_t last_heartbeat;
    bool expired;
} AH_Watchdog;

uint32_t ah_crc32(
    const void *data,
    size_t length
);

uint32_t ah_inject_bit(
    uint32_t value,
    uint8_t bit
);

AH_Result ah_dmr(
    uint32_t a,
    uint32_t b
);

AH_Result ah_tmr(
    uint32_t a,
    uint32_t b,
    uint32_t c
);

void ah_checkpoint_save(
    AH_Checkpoint *checkpoint,
    const uint32_t *state
);

bool ah_checkpoint_restore(
    const AH_Checkpoint *checkpoint,
    uint32_t *state
);

void ah_watchdog_init(
    AH_Watchdog *watchdog,
    uint32_t timeout_ms,
    uint32_t now
);

void ah_watchdog_heartbeat(
    AH_Watchdog *watchdog,
    uint32_t now
);

bool ah_watchdog_check(
    AH_Watchdog *watchdog,
    uint32_t now
);

#endif
