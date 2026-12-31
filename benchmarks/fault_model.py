import hashlib
import random


def fault_mask(
    seed,
    task,
    cycle,
    replica,
    probability
):

    if not 0 <= probability <= 1:
        raise ValueError("Invalid probability")

    key = (
        f"{seed}:{task}:{cycle}:{replica}"
    ).encode()

    digest = hashlib.blake2b(
        key,
        digest_size=16
    ).digest()

    local_seed = int.from_bytes(
        digest, "big"
    )

    rng = random.Random(local_seed)

    if rng.random() < probability:
        return 1 << rng.randrange(32)

    return 0
