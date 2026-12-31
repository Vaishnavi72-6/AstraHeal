import math


class RiskEstimator:
    def __init__(self, alpha=0.3):
        if not 0 < alpha <= 1:
            raise ValueError("Invalid alpha")

        self.alpha = alpha
        self.estimates = {}

    def update(self, task, fault_count):
        if not math.isfinite(fault_count) or fault_count < 0:
            raise ValueError("Invalid fault count")

        previous = self.estimates.get(task, 0.0)

        estimate = (
            self.alpha * fault_count
            + (1 - self.alpha) * previous
        )

        self.estimates[task] = estimate

        return estimate

    def weight(self, task):
        estimate = self.estimates.get(task, 0.0)

        return min(
            10,
            1 + int(estimate * 2)
        )

    def level(self, task):
        risk = self.weight(task)

        if risk >= 8:
            return "SEVERE"

        if risk >= 5:
            return "HIGH"

        if risk >= 3:
            return "ELEVATED"

        return "NORMAL"

    def summary(self):
        return {
            task: {
                "estimate": value,
                "weight": self.weight(task),
                "level": self.level(task)
            }
            for task, value in self.estimates.items()
        }
