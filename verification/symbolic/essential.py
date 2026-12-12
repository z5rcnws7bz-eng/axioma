"""SMT check of the truth-table condition equivalent to zero conditional entropy."""
from z3 import Bool, Or, Solver, Xor, unsat


def prove_cross_parent_test():
    outputs = [Bool(f"output_{state}") for state in range(4)]
    cases = []
    for i in range(2):
        # One construction pairs contexts by setting bit i to 0 or 1.
        contexts = [x for x in range(4) if not (x & (1 << i))]
        nondeterministic_in_context = Or(*(outputs[x] != outputs[x + (1 << i)] for x in contexts))
        # Independent construction tests any pair that differs only in i.
        essential = Or(*(Xor(outputs[x], outputs[y]) for x in range(4) for y in range(x)
                         if x ^ y == 1 << i))
        solver = Solver()
        solver.add(Xor(nondeterministic_in_context, essential))
        result = solver.check()
        if result != unsat:
            raise ValueError("SMT found disagreement with essential-dependence condition")
        cases.append(str(result))
    return cases
