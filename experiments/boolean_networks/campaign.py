"""Versioned deterministic experiments and explicit witnesses for the first campaign."""
from fractions import Fraction
from math import factorial
from pathlib import Path
import time

from .core import attractors, edges, iterate, signature
from .search import describe, search
from verification.exact.check import verify
from verification.symbolic.affine import verify_affine
from verification.symbolic.essential import prove_cross_parent_test

ROOT = Path(__file__).resolve().parents[2]
F = (0, 3, 4, 7, 2, 1, 6, 5)
G = (0, 7, 4, 3, 2, 5, 6, 1)


def all_results(seconds, stopped):
    deadline = time.monotonic() + seconds
    results = []
    for n, family, total in (
        (1, "unrestricted", 4), (2, "unrestricted", 256),
        (3, "affine", 4096), (3, "reversible", factorial(8)),
        (3, "unrestricted", 2**24),
    ):
        if stopped() or deadline <= time.monotonic():
            break
        cap = 8192 if n == 3 and family == "unrestricted" else None
        result = search(n, family, deadline - time.monotonic(), cap, stopped)
        result["domain_size"] = total
        result["exhaustive"] = result["maps"] == total
        if cap:
            result["selection"] = "lexicographic prefix, throughput pilot only"
            result["projected_full_seconds"] = (
                round(total * result["seconds"] / result["maps"], 2) if result["maps"] else None
            )
        results.append(result)
    examples = {"different_graph_and_dynamics": [describe(F), describe(G)]}
    results.append({"n": 3, "family": "explicit reversible linear witness", "witnesses": examples})
    res = {
        "definition_version": "v1", "results": results,
        "verified_witnesses": verify(results),
        "symbolic_affine": verify_affine(F, G),
        "z3_edge_equivalence_n2": prove_cross_parent_test(),
        "reversible_witness_exact_encoded": [[str(x) for x in group] for group in signature(F)],
    }
    return res


def as_bits(table):
    n = len(table).bit_length() - 1
    def label(x):
        return f"{x:0{n}b}"[::-1]
    return [f"{label(x)} → {label(y)}" for x, y in enumerate(table)]
