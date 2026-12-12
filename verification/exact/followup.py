"""Independent v0.2 checks. Use image cardinalities and graph isomorphism."""
from collections import defaultdict
from functools import cache
from itertools import combinations, permutations, product
from math import lcm

import networkx as nx

from .check import basins, graph, signatures


def support(arcs, n):
    g = nx.DiGraph()
    g.add_nodes_from(range(n))
    g.add_edges_from(arcs)
    return g


def graph_key(arcs, n):
    return min(sum(1 << (p[i] * n + p[j]) for i, j in arcs) for p in permutations(range(n)))


def independent_tables(n):
    """Build linear maps by column images; retain exactly the full-image tables."""
    size = 1 << n
    for columns in product(range(1, size), repeat=n):
        image = [0]
        for y in columns:
            image.extend([x ^ y for x in image])
        if len(set(image)) == size:
            yield tuple(image)


def ranks_by_image(table):
    n = len(table).bit_length() - 1
    result = []
    for a in range(1, len(table) - 1):
        b = (len(table) - 1) ^ a
        cross_size = len({table[x] & b for x in range(len(table)) if x & b == 0})
        result.append(cross_size.bit_length() - 1)
    return tuple(result)


def audit_fibers(n, recorded):
    expected = {tuple(r["profile"]): r for r in recorded["fiber_records"]}
    groups = defaultdict(set)
    properties = defaultdict(lambda: defaultdict(set))
    inverse_edges = defaultdict(list)
    by_loopless = defaultdict(list)
    for t in independent_tables(n):
        profile = ranks_by_image(t)
        rows = tuple(sum(1 << i for i in range(n) if t[1 << i] & (1 << j)) for j in range(n))
        groups[profile].add(rows)
        inv = tuple(sum(1 << i for i in range(n) if t.index(1 << i) & (1 << j)) for j in range(n))
        key = tuple(row ^ (row & (1 << i)) for i, row in enumerate(rows))
        inverse_edges[profile].append((rows, inv))
        by_loopless[profile, key].append(rows)
        arcs = {(i,j) for i in range(n) for j in range(n) if t[1 << i] & (1 << j)}
        sparse = {(i,j) for i,j in arcs if i != j}
        tests = {"labeled_graph": frozenset(arcs), "graph_isomorphism": graph_key(arcs, n),
                 "labeled_loopless_graph": frozenset(sparse),
                 "loopless_graph_isomorphism": graph_key(sparse, n), "arc_count": len(arcs),
                 "strong_connectivity": nx.is_strongly_connected(support(arcs, n)),
                 "cycle_type": tuple(sorted(map(len, basins(t)))),
                 "fixed_points": sum(x == y for x,y in enumerate(t))}
        for k,v in tests.items():
            properties[profile][k].add(v)
    assert set(groups) == set(expected)
    diagonals = defaultdict(list)
    for (profile, _), group in by_loopless.items():
        diagonals[profile].extend(combinations(group, 2))
    connected = [0, 0]
    for p, members in groups.items():
        assert members == set(map(tuple, expected[p]["members"]))
        assert {k: len(v) for k,v in properties[p].items()} == expected[p]["distinct_property_values"]
        moves = nx.Graph(inverse_edges[p])
        assert set(moves) == members
        for variant, field in enumerate(("single_bit_inverse_component_sizes", "diagonal_inverse_component_sizes")):
            moves.add_edges_from((a, b) for a, b in diagonals[p]
                                 if variant or sum(x != y for x, y in zip(a, b, strict=True)) == 1)
            components = {frozenset(c) for c in nx.connected_components(moves)}
            assert sorted(map(len, components)) == expected[p][field]
            connected[variant] += len(components) == 1
            if n == 3 and len(components) != 1:
                example = recorded["disconnected_example"]
                assert tuple(example["profile"]) == p == (1,) * 6
                assert components == {frozenset(map(tuple, c)) for c in example["components"]}
                assert [len(c) for c in example["components"]] == [62, 18]
                assert example["representatives"] == [[2, 4, 1], [2, 5, 6]]
                assert all(rep in c for rep, c in zip(example["representatives"], example["components"], strict=True))
    assert connected == [recorded["single_bit_inverse_connected_fibers"],
                         recorded["single_diagonal_inverse_component"]]
    assert connected == ({3: [28, 28], 4: [469, 503]}[n])
    return {"fibers": len(groups), "single_bit": connected[0], "arbitrary_diagonal": connected[1]}


def verify_linear_collision():
    """Check the printed three-variable collision directly on its truth tables."""
    left = (0, 4, 1, 5, 2, 6, 3, 7)
    right = (0, 2, 4, 6, 1, 3, 5, 7)
    first, second = graph(left), graph(right)
    assert first == {(0, 2), (1, 0), (2, 1)}
    assert second == {(0, 1), (1, 2), (2, 0)}
    p = (0, 2, 1)
    assert {(p[i], p[j]) for i, j in first} == second
    cycles = (1, 1, 3, 3)
    assert all(tuple(sorted(map(len, basins(t)))) == cycles for t in (left, right))
    x = y = tuple(range(8))
    for _ in range(3):
        x, y = tuple(left[i] for i in x), tuple(right[i] for i in y)
        assert signatures(x) == signatures(y)
    assert x == y == tuple(range(8))
    return {"period": 3, "same_labeled_graph": False, "isomorphic_graphs": True, "cycle_type": cycles}


def audit_tables(census):
    for n, family, mask_total in [(1, "unrestricted", 4), (2, "unrestricted", 256),
                                  (3, "affine", 4096), (3, "reversible", 40320)]:
        N = 1 << n
        if family == "unrestricted":
            iterator = product(range(N), repeat=N)
        elif family == "affine":
            def all_affine():
                for columns in product(range(N), repeat=n):
                    table = [0]
                    for c in columns:
                        table.extend([x ^ c for x in table])
                    for b in range(N):
                        yield tuple(y ^ b for y in table)
            iterator = all_affine()
        else:
            iterator = permutations(range(N))
        groups = defaultdict(list)
        if family == "reversible":
            # For permutations only, the cycle multiset is a complete invariant of the functional digraph.
            for t in iterator:
                key = signatures(t)
                cycle = tuple(sorted(map(len, basins(t))))
                if cycle not in groups[key]:
                    groups[key].append(cycle)
        else:
            for t in iterator:
                key = signatures(t)
                g = support(enumerate(t), N)
                if not any(nx.is_isomorphic(g, h) for h in groups[key]):
                    groups[key].append(g)
        expected = next(r for r in census if r["n"] == n and r["family"] == family)
        assert expected["maps"] == mask_total
        assert len(groups) == expected["signature_classes"]
        assert sum(len(c) > 1 for c in groups.values()) == expected["classes_with_multiple_dynamics"]
        print("Functional digraph census", n, family, len(groups), sum(len(c) > 1 for c in groups.values()), flush=True)


def independent_lag_census(n, expected):
    @cache
    def cuts(t):
        if n == 3:
            return signatures(t)
        # Uniform linear images: entropy is log2 of the count of possible projections.
        return tuple(((b.bit_count() - (len({t[x] & b for x in range(len(t)) if x & a == 0})
                                         .bit_length() - 1)),
                      (len({t[x] & b for x in range(len(t)) if x & b == 0}).bit_length() - 1))
                     for a in range(1, len(t) - 1) for b in [(len(t) - 1) ^ a])

    fibers = defaultdict(lambda: (set(), set(), set()))
    count = 0
    for t in independent_tables(n):
        arcs = {(i,j) for i in range(n) for j in range(n) if t[1 << i] & (1 << j)}
        if not nx.is_strongly_connected(support(arcs, n)):
            continue
        count += 1
        g = graph_key(arcs, n)
        period = lcm(*map(len, basins(t)))
        # Repeat from the anchored first lag. Compare the shortest divisor period.
        z = tuple(range(len(t)))
        cycle = []
        for _ in range(period):
            z = tuple(t[x] for x in z)
            cycle.append(cuts(z))
        k = next(k for k in range(1, period + 1)
                 if period % k == 0 and all(v == cycle[i % k] for i,v in enumerate(cycle)))
        graphs, linear_types, affine_types = fibers[tuple(cycle[:k])]
        graphs.add(g)
        linear_types.add(tuple(sorted(map(len, basins(t)))))
        for offset in range(len(t)):
            affine = tuple(y ^ offset for y in t)
            if n == 3:
                assert signatures(affine) == signatures(t)
            affine_types.add(tuple(sorted(map(len, basins(affine)))))
    # Every offset has the same interaction graph; powers differ from M^k only by output translations.
    for affine, record in enumerate(expected):
        observed = (count * ((1 << n) if affine else 1), len(fibers),
                    sum(len(g) > 1 for g, _, _ in fibers.values()),
                    sum(len(group[1 + affine]) > 1 for group in fibers.values()))
        assert observed == record, (n, observed, record)
        print("Independent strongly connected all-lag census", n, "affine" if affine else "linear", observed, flush=True)


def verify_witness(records):
    left, right = [tuple(record["table"]) for record in records]
    n = len(left).bit_length() - 1
    exact = []
    for t, record in zip((left, right), records, strict=True):
        assert sorted(t) == list(range(len(t)))
        arcs = graph(t)
        assert arcs == set(map(tuple, record["arcs"]))
        assert nx.is_strongly_connected(support(arcs, n))
        cycles = basins(t)
        assert set(cycles) == set(map(tuple, record["cycle_decomposition"]))
        assert sorted(map(len, cycles)) == list(record["cycle_type"])
        assert record["order"] == lcm(*map(len, cycles))
        exact.append((arcs, tuple(sorted(map(len, cycles)))))
    assert exact[0][1] != exact[1][1]
    isomorphic = nx.is_isomorphic(support(exact[0][0], n), support(exact[1][0], n))
    assert isomorphic == (records[0]["graph_key"] == records[1]["graph_key"])
    period = lcm(*(record["order"] for record in records))
    x = y = tuple(range(len(left)))
    for lag in range(1, period + 1):
        x, y = tuple(left[i] for i in x), tuple(right[i] for i in y)
        assert signatures(x) == signatures(y), lag
    assert x == y == tuple(range(len(left)))
    return {"period": period, "isomorphic_graphs": isomorphic,
            "cycle_types": [kind for _,kind in exact]}
