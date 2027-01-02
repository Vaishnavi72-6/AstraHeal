from z3 import (
    BitVec, And, Or, Not, Implies,
    Solver, sat, unsat
)


def prove(name, assumptions, property_):

    solver = Solver()

    solver.add(*assumptions)
    solver.add(Not(property_))

    result = solver.check()

    if result == unsat:
        print(f"PROVED: {name}")
    else:
        print(f"NOT PROVED: {name}")
        raise RuntimeError(str(result))


def main():

    expected = BitVec("expected", 32)

    a = BitVec("replica_a", 32)
    b = BitVec("replica_b", 32)
    c = BitVec("replica_c", 32)
    d = BitVec("replica_d", 32)

    # DMR: at least one replica is correct.
    dmr_assumption = Or(
        a == expected,
        b == expected
    )

    prove(
        "DMR cannot accept an incorrect output "
        "when at least one replica is correct",
        [dmr_assumption],
        Implies(a == b, a == expected)
    )

    # Exactly one incorrect DMR replica.
    one_fault = Or(
        And(a == expected, b != expected),
        And(a != expected, b == expected)
    )

    prove(
        "DMR detects a single incorrect replica",
        [one_fault],
        a != b
    )

    # TMR: at least two correct replicas.
    tmr_assumption = Or(
        And(a == expected, b == expected),
        And(a == expected, c == expected),
        And(b == expected, c == expected)
    )

    prove(
        "TMR has a correct majority "
        "when at least two replicas are correct",
        [tmr_assumption],
        Or(
            And(a == b, a == expected),
            And(a == c, a == expected),
            And(b == c, b == expected)
        )
    )

    prove(
        "TMR cannot have an incorrect majority "
        "under the single-replica fault assumption",
        [tmr_assumption],
        And(
            Implies(a == b, a == expected),
            Implies(a == c, a == expected),
            Implies(b == c, b == expected)
        )
    )

    # Two DMR attempts, at least one correct
    # replica in each pair.
    retry_assumption = And(
        Or(a == expected, b == expected),
        Or(c == expected, d == expected)
    )

    prove(
        "Bounded DMR retry cannot accept "
        "an incorrect output under its fault assumption",
        [retry_assumption],
        And(
            Implies(a == b, a == expected),
            Implies(
                And(a != b, c == d),
                c == expected
            )
        )
    )

    prove(
        "Bounded DMR retry succeeds when "
        "at least one attempt has two correct replicas",
        [
            retry_assumption,
            Or(
                And(a == expected, b == expected),
                And(c == expected, d == expected)
            )
        ],
        Or(
            And(a == b, a == expected),
            And(a != b, c == d, c == expected)
        )
    )

    # Demonstrate a known DMR limitation.
    solver = Solver()

    solver.add(a == b)
    solver.add(a != expected)

    assert solver.check() == sat

    print(
        "COUNTEREXAMPLE CONFIRMED: "
        "identical corruption can defeat DMR"
    )

    print("\nALL SIX CONDITIONAL PROPERTIES PROVED")


if __name__ == "__main__":
    main()
