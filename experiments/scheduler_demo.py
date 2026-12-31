from core.scheduler import Scheduler
from core.workload import spacecraft_workload

tasks = spacecraft_workload()

print("===== ASTRAHEAL REAL-TIME SCHEDULER =====")

utilization = sum(task.utilization for task in tasks)

print(f"Theoretical CPU demand: {utilization:.2%}")

scheduler = Scheduler(tasks, policy="criticality")

result = scheduler.run(1000)

print("Simulation duration:", result["duration"], "ms")
print(f"CPU utilization: {result['cpu_utilization']:.2%}")
print("Preemptions:", result["preemptions"])

print("\n===== TASK PERFORMANCE =====")

print(
    f"{'Task':<22}"
    f"{'Released':>10}"
    f"{'Completed':>12}"
    f"{'Missed':>10}"
    f"{'Pending':>10}"
)

for name, stats in result["tasks"].items():
    print(
        f"{name:<22}"
        f"{stats['released']:>10}"
        f"{stats['completed']:>12}"
        f"{stats['missed']:>10}"
        f"{stats['pending']:>10}"
    )

total_missed = sum(
    stats["missed"]
    for stats in result["tasks"].values()
)

print("\nTotal deadline misses:", total_missed)
