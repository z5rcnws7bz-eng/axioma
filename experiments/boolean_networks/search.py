"""Streaming enumeration retaining one representative per observed property in each class."""
import time
from collections import Counter, defaultdict
from itertools import islice

from .core import attractors, cube_key, dynamical_key, edges, graph_key, iterate, signature, tables


def describe(table):
    return {"table": table, "edges": edges(table), "attractors": attractors(table),
            "cube_key": cube_key(table), "dynamic_key": dynamical_key(table),
            "graph_key": graph_key(table)}


def search(n, kind, seconds, cap=None, stopped=lambda: False):
    if not 1 <= n <= 3:
        raise ValueError("initial census supports 1..3 variables")
    begin = time.monotonic()
    counts = Counter()
    s1_classes = set()
    witnesses = {}
    representatives = defaultdict(list)
    graphs = defaultdict(set)
    dynamics = defaultdict(set)
    cubes, graphs_all, dynamics_all = set(), set(), set()
    iterator = tables(n, kind)
    if cap is not None:
        iterator = islice(iterator, cap)
    for table in iterator:
        if stopped() or time.monotonic() - begin >= seconds:
            break
        s = signature(table)
        s1_classes.add(s[0])
        counts[s] += 1
        graph = graph_key(table)
        dyn = dynamical_key(table)
        cube = cube_key(table)
        graphs[s].add(graph)
        dynamics[s].add(dyn)
        graphs_all.add(graph)
        dynamics_all.add(dyn)
        cubes.add(cube)
        for other in representatives[s]:
            other_graph, other_dyn, other_table = other
            for label, condition in (
                ("different_graph", graph != other_graph),
                ("different_attractors", sorted((len(c), b) for c,b in attractors(table))
                 != sorted((len(c), b) for c,b in attractors(other_table))),
                ("different_graph_and_dynamics", graph != other_graph and dyn != other_dyn),
                ("lag2_separates", signature(iterate(table, 2)) != signature(iterate(other_table, 2))),
            ):
                if condition and label not in witnesses:
                    witnesses[label] = [describe(other_table), describe(table)]
            if len(witnesses) == 4:
                break
        if len(witnesses) < 4 and (graph, dyn) not in [(g, d) for g, d, _ in representatives[s]]:
            # Keep a representative even for equal graph/dynamics when lag 2 differs.
            representatives[s].append((graph, dyn, table))
        elif len(witnesses) < 4 and not any(signature(iterate(t, 2)) == signature(iterate(table, 2))
                                              for _, _, t in representatives[s]):
            representatives[s].append((graph, dyn, table))
    return {"n": n, "family": kind, "maps": counts.total(), "s1_classes": len(s1_classes),
            "signature_classes": len(counts), "collision_classes": sum(c > 1 for c in counts.values()),
            "graph_classes": len(graphs_all), "dynamic_classes": len(dynamics_all),
            "cube_classes": len(cubes), "maps_per_signature": dict(sorted(Counter(counts.values()).items())),
            "classes_with_multiple_graphs": sum(len(g) > 1 for g in graphs.values()),
            "classes_with_multiple_dynamics": sum(len(d) > 1 for d in dynamics.values()),
            "seconds": round(time.monotonic() - begin, 4), "witnesses": witnesses}
