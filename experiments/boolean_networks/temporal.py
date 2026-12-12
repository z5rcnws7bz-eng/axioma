"""Exact all-lag profiles on the strongly connected three-variable reversible domain."""
from collections import defaultdict
from functools import cache
from math import lcm

from .core import attractors, edges, graph_key, iterate, signature, tables

P = (0, 2, 6, 5, 3, 4, 1, 7)
Q = (0, 2, 7, 4, 5, 3, 6, 1)


def strongly_connected(table):
    n = len(table).bit_length() - 1
    graph = edges(table)
    for i in range(n):
        seen = {i}
        for _ in range(n - 1):
            seen.update(j for k, j in graph if k in seen)
        if len(seen) != n:
            return False
    return True


def temporal_classes(kind):
    """Repeating exact signature profiles keyed by their shortest anchored period."""
    exact = cache(signature)
    fibers = defaultdict(lambda: (set(), set()))

    def profile(table, order):
        powers = tuple(exact(iterate(table, k)) for k in range(1, order + 1))
        return next(powers[:p] for p in range(1, order + 1)
                    if order % p == 0 and powers[:p] * (order // p) == powers)

    count = 0
    for table in tables(3, kind):
        if len(set(table)) != 8 or not strongly_connected(table):
            continue
        cycle_type = tuple(sorted(len(c) for c, _ in attractors(table)))
        graph_types, cycle_types = fibers[profile(table, lcm(*cycle_type))]
        graph_types.add(graph_key(table))
        cycle_types.add(cycle_type)
        count += 1
    return {"domain": kind, "maps": count, "all_lag_classes": len(fibers),
            "classes_with_distinct_graphs": sum(len(g) > 1 for g, _ in fibers.values()),
            "classes_with_distinct_cycle_types": sum(len(d) > 1 for _, d in fibers.values())}


def verify_period_three():
    from verification.exact.check import graph as arcs, basins, signatures, graph_isomorphic
    x, y = list(P), list(Q)
    profile = []
    for i in range(3):
        sa, sb = signatures(x), signatures(y)
        if sa != sb:
            raise ValueError(f"period-three witness differs at lag {i+1}")
        profile.append([[str(v) for v in group] for group in sa])
        x, y = [P[j] for j in x], [Q[j] for j in y]
        if i == 1 and (x != list(range(8)) or y != list(range(8))):
            raise ValueError("pair is not of order dividing three")
    if graph_isomorphic(P, Q) or not all(strongly_connected(t) for t in (P, Q)):
        raise ValueError("pair fails strong graph non-identifiability")
    return {"tables": [P, Q], "graphs": [sorted(arcs(t)) for t in (P,Q)],
            "basins": [list(basins(t).items()) for t in (P,Q)], "exact_profile": profile}


def evidence():
    return {"witness": verify_period_three(),
            "census": [temporal_classes(k) for k in ("linear", "affine", "reversible")]}
