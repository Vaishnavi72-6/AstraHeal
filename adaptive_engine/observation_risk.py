import math


def detection_probability(p, mode):
    if not 0 <= p <= 1:
        raise ValueError("Invalid fault probability")

    if mode == "NONE":
        return 0.0

    if mode == "DMR":
        return 1 - (1 - p)**2 - p**2 / 32

    if mode == "TMR":
        return 1 - (1 - p)**3 - p**3 / 1024

    raise ValueError("Unsupported observation mode")


class ObservationRiskEstimator:

    def __init__(self, grid_size=1001):
        if grid_size < 2:
            raise ValueError("Grid must contain at least two points")

        self.grid = [
            i / grid_size
            for i in range(grid_size)
        ]

        # Discretized Beta(1, 19) prior.
        prior = [(1 - p)**18 for p in self.grid]
        total = sum(prior)

        self.prior = [x / total for x in prior]

        self.posteriors = {}
        self.exposures = {}

    def posterior(self, task):
        return self.posteriors.get(task, self.prior)

    def update(self, task, mode, trials, detected):

        if mode not in ("NONE", "DMR", "TMR"):
            raise ValueError("Unsupported observation mode")

        if not isinstance(trials, int):
            raise ValueError("Trials must be an integer")

        if not isinstance(detected, int):
            raise ValueError("Detected must be an integer")

        if trials < 0 or not 0 <= detected <= trials:
            raise ValueError("Invalid observations")

        if mode == "NONE":
            if detected:
                raise ValueError("NONE cannot detect these faults")
            return self.estimate(task)

        if trials == 0:
            return self.estimate(task)

        previous = self.posterior(task)
        log_weights = []
        epsilon = 1e-15

        for p, prior in zip(self.grid, previous):

            q = detection_probability(p, mode)
            q = max(epsilon, min(1 - epsilon, q))

            log_weight = (
                math.log(max(prior, 1e-300))
                + detected * math.log(q)
                + (trials - detected) * math.log1p(-q)
            )

            log_weights.append(log_weight)

        maximum = max(log_weights)

        weights = [
            math.exp(x - maximum)
            for x in log_weights
        ]

        total = sum(weights)

        self.posteriors[task] = [
            x / total for x in weights
        ]

        self.exposures[task] = (
            self.exposures.get(task, 0) + trials
        )

        return self.estimate(task)

    def estimate(self, task):
        return sum(
            p * weight
            for p, weight in zip(
                self.grid, self.posterior(task)
            )
        )

    def upper_bound(self, task, confidence=0.95):

        if not 0 < confidence < 1:
            raise ValueError("Invalid confidence")

        cumulative = 0.0

        for p, weight in zip(
            self.grid, self.posterior(task)
        ):
            cumulative += weight

            if cumulative >= confidence:
                return p

        return self.grid[-1]

    def weight(self, task):
        return min(
            10,
            1 + int(10 * self.upper_bound(task))
        )

    def summary(self, task):
        return {
            "estimated_probability": self.estimate(task),
            "upper_credible_bound": self.upper_bound(task),
            "observed_jobs": self.exposures.get(task, 0),
            "risk_weight": self.weight(task)
        }
