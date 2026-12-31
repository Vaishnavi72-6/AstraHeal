import json
from pathlib import Path

from formal_verification.proofs import run_all
from formal_verification.counterexamples import (
    tmr_double_fault
)


results = run_all()

print("===== ASTRAHEAL FORMAL VERIFICATION =====")

for index, result in enumerate(results, 1):
    print(
        f"P{index}: {result['property']:<38}"
        f"{'VERIFIED' if result['verified'] else 'FAILED'}"
    )

    print("    Solver:", result["status"])

print("\n===== COUNTEREXAMPLE ANALYSIS =====")

counterexample = tmr_double_fault()

print(json.dumps(counterexample, indent=4))

Path("results").mkdir(exist_ok=True)

with open("results/formal_verification.json", "w") as file:
    json.dump({
        "proofs": results,
        "counterexample": counterexample
    }, file, indent=4)

print("\nVerification results saved.")
