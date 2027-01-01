import argparse
import csv
from pathlib import Path

from benchmarks.run_v2 import run_v2


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--seeds", type=int, default=2)
    parser.add_argument("--windows", type=int, default=5)

    parser.add_argument(
        "--probabilities",
        type=float,
        nargs="+",
        default=[0.01, 0.10, 0.30]
    )

    parser.add_argument(
        "--output",
        default="results/v2/pilot.csv"
    )

    args = parser.parse_args()

    if args.seeds < 1 or args.windows < 1:
        parser.error("Seeds and windows must be positive")

    if any(
        not 0 <= p <= 1
        for p in args.probabilities
    ):
        parser.error("Invalid probability")

    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)

    variants = [
        (False, False),
        (True, False),
        (True, True)
    ]

    total = (
        len(args.probabilities)
        * args.seeds
        * len(variants)
    )

    completed = 0
    jobs = 0

    with path.open("x", newline="") as file:

        writer = None

        for probability in args.probabilities:

            for seed in range(args.seeds):

                for adaptive, probes in variants:

                    result = run_v2(
                        probability,
                        seed,
                        args.windows,
                        adaptive,
                        probes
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
                    jobs += result["jobs"]

                    print(
                        f"[{completed}/{total}] "
                        f"{result['architecture']} "
                        f"p={probability:.2f} "
                        f"seed={seed} "
                        f"correctness="
                        f"{result['correctness_percent']:.2f}% "
                        f"loss="
                        f"{result['weighted_loss_per_job']:.4f}",
                        flush=True
                    )

    print("\nCAMPAIGN COMPLETE")
    print("Experiments:", completed)
    print("Simulated jobs:", jobs)
    print("Results:", path)


if __name__ == "__main__":
    main()
