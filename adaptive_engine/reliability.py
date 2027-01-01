def outcome_probabilities(p, mode):

    if not 0 <= p <= 1:
        raise ValueError("Invalid probability")

    if mode == "NONE":

        correct = 1 - p
        wrong = p
        rejected = 0.0

    elif mode in ("DMR", "DMR_RETRY"):

        correct = (1 - p)**2
        wrong = p**2 / 32
        rejected = 1 - correct - wrong

        if mode == "DMR_RETRY":

            correct *= 1 + rejected
            wrong *= 1 + rejected
            rejected **= 2

    elif mode == "TMR":

        correct = (1 - p)**3 + 3*p*(1 - p)**2

        wrong = (
            3*p**2 / 32
            - 2*p**3 / 1024
        )

        rejected = 1 - correct - wrong

    else:
        raise ValueError("Unsupported mode")

    return {
        "correct": correct,
        "wrong": wrong,
        "rejected": max(0.0, rejected)
    }


def expected_loss(p, mode):

    outcomes = outcome_probabilities(p, mode)

    return (
        10 * outcomes["wrong"]
        + 3 * outcomes["rejected"]
    )
