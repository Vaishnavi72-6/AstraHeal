from z3 import (
    Solver, BitVec, If, Sum, sat
)


def tmr_double_fault():
    correct = BitVec("correct", 32)

    a = BitVec("a", 32)
    b = BitVec("b", 32)
    c = BitVec("c", 32)

    solver = Solver()

    solver.add(correct == 150)

    solver.add(
        Sum([
            If(a != correct, 1, 0),
            If(b != correct, 1, 0),
            If(c != correct, 1, 0)
        ]) == 2
    )

    majority = If(
        a == b, a,
        If(b == c, b, c)
    )

    solver.add(majority != correct)

    if solver.check() == sat:
        model = solver.model()

        return {
            "counterexample_found": True,
            "correct": model.eval(correct).as_long(),
            "replicas": [
                model.eval(v).as_long()
                for v in (a, b, c)
            ],
            "voted_output":
                model.eval(majority).as_long()
        }

    return {
        "counterexample_found": False
    }
