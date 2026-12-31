from z3 import (
    Solver, BitVec, Int, Bool,
    If, Sum, And, Or, Not, unsat
)


def verify(name, assumptions, violation):
    solver = Solver()

    solver.add(*assumptions)
    solver.add(violation)

    status = solver.check()

    return {
        "property": name,
        "status": str(status),
        "verified": status == unsat,
        "counterexample": (
            str(solver.model())
            if str(status) == "sat"
            else None
        )
    }


def verify_tmr():
    correct = BitVec("correct", 32)

    a = BitVec("replica_a", 32)
    b = BitVec("replica_b", 32)
    c = BitVec("replica_c", 32)

    faults = Sum([
        If(a != correct, 1, 0),
        If(b != correct, 1, 0),
        If(c != correct, 1, 0)
    ])

    majority = If(
        a == b, a,
        If(b == c, b, c)
    )

    return verify(
        "TMR single-fault tolerance",
        [faults <= 1],
        majority != correct
    )


def verify_dmr():
    correct = BitVec("expected", 32)
    a = BitVec("dmr_a", 32)
    b = BitVec("dmr_b", 32)

    faults = Sum([
        If(a != correct, 1, 0),
        If(b != correct, 1, 0)
    ])

    return verify(
        "DMR single-fault detection",
        [faults == 1],
        a == b
    )


def verify_recovery_bound():
    limit = Int("retry_limit")
    attempts = Int("attempts")
    success = Bool("success")

    next_attempts = If(
        And(Not(success), attempts < limit),
        attempts + 1,
        attempts
    )

    return verify(
        "Bounded recovery attempts",
        [
            limit >= 1,
            attempts >= 0,
            attempts <= limit
        ],
        next_attempts > limit
    )


def verify_failed_recovery():
    success = Bool("recovery_success")

    NORMAL = 0
    SAFE_MODE = 2

    next_mode = If(
        success, NORMAL, SAFE_MODE
    )

    return verify(
        "Failed recovery enters safe mode",
        [Not(success)],
        next_mode == NORMAL
    )


def verify_safe_mode():
    current = Int("current_mode")
    success = Bool("successful_recovery")

    NORMAL = 0
    SAFE_MODE = 2

    next_mode = If(
        current == SAFE_MODE,
        SAFE_MODE,
        If(success, NORMAL, SAFE_MODE)
    )

    return verify(
        "Safe-mode persistence",
        [current == SAFE_MODE],
        next_mode != SAFE_MODE
    )


def verify_budget():
    cpu = Int("cpu_cost")
    memory = Int("memory_cost")
    energy = Int("energy_cost")

    return verify(
        "Resource constraint consistency",
        [
            cpu >= 0, cpu <= 95,
            memory >= 0, memory <= 2048,
            energy >= 0, energy <= 100
        ],
        Or(
            cpu > 95,
            memory > 2048,
            energy > 100
        )
    )


def run_all():
    return [
        verify_tmr(),
        verify_dmr(),
        verify_recovery_bound(),
        verify_failed_recovery(),
        verify_safe_mode(),
        verify_budget()
    ]
