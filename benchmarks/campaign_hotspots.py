import argparse
import csv
import json
from pathlib import Path

from core.workload import spacecraft_workload
from benchmarks.run_v2 import run_v2


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--seeds", type=int, default=3)
    parser.add_argument("--seed-start", type=int, default=0)
    parser.add_argument("--confirmatory", action="store_true")
    parser.add_argument("--windows", type=int, default=10)

    parser.add_argument(
        "--output",
        default="results/v2/hotspot_pilot.csv"
    )

    args = parser.parse_args()

    if args.seeds < 1 or args.windows < 1:
        parser.error("Seeds and windows must be positive")

    hotspots = [
        task.name
        for task in spacecraft_workload()
    ]

    variants = [
        (False, False, False),
        (True, False, False),
        (True, True, False),
        (True, False, True)
    ]

    if args.confirmatory:
        variants = [
            (False, False, False),
            (True, False, False)
        ]

    total = len(hotspots) * len(variants) * args.seeds

    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)

    completed = 0
    total_jobs = 0

    with path.open("x", newline="") as file:

        writer = None

        for hotspot in hotspots:

            for seed in range(
                args.seed_start,
                args.seed_start + args.seeds
            ):

                for adaptive, probes, pooled in variants:

                    result = run_v2(
                        probability=0.01,
                        seed=seed,
                        windows=args.windows,
                        adaptive=adaptive,
                        probes=probes,
                        pooled=pooled,
                        task_probabilities={
                            hotspot: 0.30
                        }
                    )

                    result["hotspot"] = hotspot

                    result["estimated_hotspot_probability"] = (
                        result["final_risk_estimates"][hotspot]
                    )

                    for key in (
                        "final_risk_estimates",
                        "final_configuration"
                    ):
                        result[key] = json.dumps(
                            result[key]
                        )

                    if writer is None:

                        writer = csv.DictWriter(
                            file,
                            fieldnames=result.keys()
                        )

                        writer.writeheader()

                    writer.writerow(result)
                    file.flush()

                    completed += 1
                    total_jobs += result["jobs"]

                    print(
                        f"[{completed}/{total}] "
                        f"{hotspot} | "
                        f"{result['architecture']} | "
                        f"seed={seed} | "
                        f"loss="
                        f"{result['weighted_loss_per_job']:.4f}",
                        flush=True
                    )

    print("\nHOTSPOT CAMPAIGN COMPLETE")
    print("Experiments:", completed)
    print("Simulated jobs:", total_jobs)
    print("Results:", path)


if __name__ == "__main__":
    main()
