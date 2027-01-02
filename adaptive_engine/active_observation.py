class ActiveObservationController:

    def __init__(self, tasks, max_gap=2):

        if max_gap < 1:
            raise ValueError("Invalid observation interval")

        self.tasks = list(tasks)
        self.max_gap = max_gap

        self.last_observed = {
            task.name: -1
            for task in self.tasks
        }

    def select_plan(
        self,
        optimizer,
        probabilities,
        window
    ):

        nominal = optimizer.optimize(probabilities)

        if nominal["status"] != "OPTIMAL":
            return nominal, None

        stale = [
            task
            for task in self.tasks

            if window - self.last_observed[
                task.name
            ] >= self.max_gap

            and nominal["configuration"][
                task.name
            ] == "NONE"
        ]

        stale.sort(
            key=lambda task: (
                self.last_observed[task.name],
                -int(task.criticality),
                task.name
            )
        )

        for task in stale:

            candidate = optimizer.optimize(
                probabilities,
                required_observation=task.name
            )

            if candidate["status"] == "OPTIMAL":
                return candidate, task.name

        # Preserve resource feasibility when
        # no diagnostic allocation is possible.
        return nominal, None

    def record(self, configuration, window):

        for task, mode in configuration.items():

            if mode in (
                "DMR", "TMR", "DMR_RETRY"
            ):
                self.last_observed[task] = window
