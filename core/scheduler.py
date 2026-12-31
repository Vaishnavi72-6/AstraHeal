from core.task import Job


class Scheduler:
    def __init__(self, tasks, policy="criticality"):
        if policy not in ("criticality", "edf"):
            raise ValueError("Unsupported policy")

        self.tasks = list(tasks)
        self.policy = policy

        if len({t.name for t in self.tasks}) != len(self.tasks):
            raise ValueError("Task names must be unique")

        self.reset()

    def reset(self):
        self.ready_queue = []
        self.timeline = []
        self.busy_time = 0
        self.preemptions = 0
        self.previous_job = None

        self.statistics = {
            task.name: {
                "released": 0,
                "completed": 0,
                "missed": 0,
                "cpu_time": 0
            }
            for task in self.tasks
        }

    def release_jobs(self, time):
        for task in self.tasks:
            if time % task.period == 0:
                stats = self.statistics[task.name]
                stats["released"] += 1

                job = Job(
                    task=task,
                    job_id=stats["released"],
                    release_time=time,
                    absolute_deadline=time + task.deadline,
                    remaining_time=task.execution_time
                )

                self.ready_queue.append(job)

    def check_deadlines(self, time):
        active_jobs = []

        for job in self.ready_queue:
            if time >= job.absolute_deadline:
                self.statistics[job.task.name]["missed"] += 1
            else:
                active_jobs.append(job)

        self.ready_queue = active_jobs

    def select_job(self):
        if not self.ready_queue:
            return None

        if self.policy == "edf":
            return min(
                self.ready_queue,
                key=lambda job: (
                    job.absolute_deadline,
                    job.release_time,
                    job.task.name
                )
            )

        return min(
            self.ready_queue,
            key=lambda job: (
                -int(job.task.criticality),
                job.absolute_deadline,
                job.release_time,
                job.task.name
            )
        )

    def run(self, duration):
        if duration <= 0:
            raise ValueError("Duration must be positive")

        self.reset()

        for time in range(duration):
            self.check_deadlines(time)
            self.release_jobs(time)

            job = self.select_job()

            if job is None:
                self.timeline.append((time, "IDLE"))
                self.previous_job = None
                continue

            if (
                self.previous_job is not None
                and self.previous_job is not job
                and self.previous_job in self.ready_queue
            ):
                self.preemptions += 1

            job.remaining_time -= 1
            self.busy_time += 1

            stats = self.statistics[job.task.name]
            stats["cpu_time"] += 1

            self.timeline.append((time, job.task.name))

            if job.remaining_time == 0:
                stats["completed"] += 1
                self.ready_queue.remove(job)
                self.previous_job = None
            else:
                self.previous_job = job

        self.check_deadlines(duration)

        return {
            "duration": duration,
            "cpu_utilization": self.busy_time / duration,
            "preemptions": self.preemptions,
            "tasks": {
                name: {
                    **stats,
                    "pending": sum(
                        job.task.name == name
                        for job in self.ready_queue
                    )
                }
                for name, stats in self.statistics.items()
            }
        }
