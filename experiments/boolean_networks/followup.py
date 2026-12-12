"""Exhaustive rank fibers and bounded reversible-network follow-up."""
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations, permutations, product
from math import lcm
from random import Random

from .core import attractors, edges, signature
from .temporal import strongly_connected


def matrix_rank(rows):
    basis = {}
    for row in rows:
        while row:
            pivot = row.bit_length()
            if pivot not in basis:
                basis[pivot] = row
                break
            row ^= basis[pivot]
    return len(basis)


def binary_maps(n):
    states = range(1 << n)
    for rows in product(states, repeat=n):
        if matrix_rank(rows) == n:
            yield rows, tuple(sum(((row & x).bit_count() % 2) << i
                                  for i, row in enumerate(rows)) for x in states)


def composition(left, right):
    return tuple(left[x] for x in right)


def cycle_type(table):
    return tuple(sorted(len(cycle) for cycle, _ in attractors(table)))


@cache
def canonical_arcs(arcs, n):
    return min(tuple(sorted((p[i], p[j]) for i, j in arcs)) for p in permutations(range(n)))


def row_profile(rows):
    full = (1 << len(rows)) - 1
    crossing, principal = [], []
    for a in range(1, full):
        b = full ^ a
        selected = [row for i, row in enumerate(rows) if b & (1 << i)]
        crossing.append(matrix_rank(row & a for row in selected))
        principal.append(b.bit_count() - matrix_rank(row & b for row in selected))
    return tuple(crossing), tuple(principal)


def rank_fibers(n):
    fibers = defaultdict(list)
    for rows, table in binary_maps(n):
        arcs = edges(table)
        off_diagonal = tuple((i, j) for i, j in arcs if i != j)
        info = {"labeled_graph": arcs, "graph_isomorphism": canonical_arcs(arcs, n),
                "labeled_loopless_graph": off_diagonal,
                "loopless_graph_isomorphism": canonical_arcs(off_diagonal, n),
                "arc_count": len(arcs), "strong_connectivity": strongly_connected(table),
                "cycle_type": cycle_type(table), "fixed_points": sum(i == y for i, y in enumerate(table))}
        fibers[row_profile(rows)[0]].append((rows, info))
    records = []
    disconnected = None
    for profile, entries in sorted(fibers.items()):
        properties = {key: len({entry[key] for _, entry in entries}) for key in entries[0][1]}
        members = [rows for rows, _ in entries]
        arbitrary = rank_move_components(members, single_bit=False)
        single = rank_move_components(members, single_bit=True)
        records.append({"profile": profile, "members": [rows for rows, _ in entries],
                        "distinct_property_values": properties,
                        "diagonal_inverse_component_sizes": sorted(map(len, arbitrary)),
                        "single_bit_inverse_component_sizes": sorted(map(len, single))})
        if n == 3 and len(arbitrary) > 1:
            assert disconnected is None
            u, w = (2, 4, 1), (2, 5, 6)
            assert any(u in c and w not in c for c in arbitrary)
            assert set(arbitrary) == set(single)
            disconnected = {"profile": profile, "representatives": [u, w],
                            "components": [sorted(next(c for c in arbitrary if rep in c))
                                           for rep in (u, w)]}
    constant = {key: sum(r["distinct_property_values"][key] == 1 for r in records)
                for key in records[0]["distinct_property_values"]}
    examples = {}
    for key, count in constant.items():
        if count < len(records):
            profile, entries = next((p, es) for p, es in sorted(fibers.items())
                                    if len({data[key] for _, data in es}) > 1)
            first = entries[0]
            second = next(e for e in entries if e[1][key] != first[1][key])
            examples[key] = {"profile": profile, "matrices": [first[0], second[0]],
                             "property_values": [first[1][key], second[1][key]]}
    return {"n": n, "matrices": sum(len(e) for e in fibers.values()), "fibers": len(records),
            "size_distribution": sorted(Counter(len(e) for e in fibers.values()).items()),
            "constant_by_property": constant, "examples": examples,
            "single_diagonal_inverse_component": sum(len(r["diagonal_inverse_component_sizes"]) == 1 for r in records),
            "single_bit_inverse_connected_fibers": sum(len(r["single_bit_inverse_component_sizes"]) == 1
                                                       for r in records),
            "disconnected_example": disconnected, "fiber_records": records}


def details(table):
    n = len(table).bit_length() - 1
    return {"table": table, "arcs": edges(table), "cycle_type": cycle_type(table),
            "cycle_decomposition": [cycle for cycle, _ in attractors(table)],
            "order": lcm(*cycle_type(table)), "graph_key": canonical_arcs(edges(table), n)}


def linear_affine():
    n = 4
    states = tuple(range(1 << n))
    fibers = defaultdict(list)
    @cache
    def exact(t):
        rows = tuple(sum(((t[1 << i] >> j) & 1) << i for i in range(n)) for j in range(n))
        return row_profile(rows)

    for rows, table in binary_maps(n):
        if not strongly_connected(table):
            continue
        profile, power = [], table
        while True:
            profile.append(exact(power))
            if power == states:
                break
            power = composition(table, power)
        period = len(profile)
        key = next(tuple(profile[:k]) for k in range(1, period + 1)
                   if period % k == 0 and profile[:k] * (period // k) == profile)
        fibers[key].append(table)

    def scan(affine):
        mixed_graphs = mixed_cycles = mixed_both = 0
        witness = None
        count = 0
        for fiber in fibers.values():
            graphs = defaultdict(dict)
            for t in fiber:
                key = canonical_arcs(edges(t), n)
                for offset in states if affine else (0,):
                    observed = tuple(y ^ offset for y in t)
                    graphs[key][cycle_type(observed)] = observed
                    count += 1
            different_graphs = len(graphs) > 1
            different_cycles = len(set().union(*(set(c) for c in graphs.values()))) > 1
            mixed_graphs += different_graphs
            mixed_cycles += different_cycles
            mixed_both += different_graphs and different_cycles
            if different_cycles and (witness is None or
                                     (different_graphs and witness[0]["graph_key"] == witness[1]["graph_key"])):
                picks = [(g, c, t) for g, values in graphs.items() for c, t in values.items()]
                (_, _, t), (_, _, u) = next((left, right) for left, right in combinations(picks, 2)
                                                 if left[1] != right[1] and
                                                 (not different_graphs or left[0] != right[0]))
                witness = [details(t), details(u)]
        return {"maps": count, "profiles": len(fibers), "multiple_graph_types": mixed_graphs,
                "multiple_cycle_types": mixed_cycles, "multiple_both": mixed_both, "witness": witness}

    return {"linear": scan(False), "affine": scan(True)}


def is_affine(table):
    base = table[0]
    columns = [table[1 << i] ^ base for i in range(4)]
    for x, y in enumerate(table):
        value = base
        for i in range(4):
            if x & (1 << i):
                value ^= columns[i]
        if value != y:
            return False
    return True


def involutions():
    """Exhaust short matchings and sample the larger fixed-cycle families."""
    states = tuple(range(16))
    sizes = {}
    groups = defaultdict(lambda: defaultdict(dict))
    rng = Random(72437)

    def observe(pairs, covered):
        table = list(states)
        for a, b in pairs:
            table[a], table[b] = b, a
        covered.add(tuple(table))

    for count in range(1, 9):
        covered = set()
        if count <= 2:
            for moved in combinations(states, 2 * count):
                a, *tail = moved
                for b in tail:
                    other = [x for x in tail if x != b]
                    pairs = [(a, b)] + ([tuple(other)] if other else [])
                    observe(pairs, covered)
        else:
            for _ in range(512):
                moved = rng.sample(states, 2 * count)
                observe(zip(moved[::2], moved[1::2]), covered)
        eligible = 0
        for t in sorted(covered):
            if not strongly_connected(t) or is_affine(t):
                continue
            eligible += 1
            groups[signature(t)][canonical_arcs(edges(t), 4)][count] = t
        sizes[count] = {"method": "exhaustive" if count <= 2 else "seeded sample",
                        "draws": None if count <= 2 else 512, "distinct_maps_examined": len(covered),
                        "nonlinear_strongly_connected": eligible}

    witness = None
    for graphs in groups.values():
        if len(set().union(*(set(c) for c in graphs.values()))) < 2:
            continue
        if witness and (len(graphs) == 1 or witness[0]["graph_key"] != witness[1]["graph_key"]):
            continue
        g, c, t = next((g, c, t) for g, values in graphs.items() for c, t in values.items())
        u = next(t for h, values in graphs.items() for d,t in values.items()
                 if d != c and (h != g or len(graphs) == 1))
        witness = [details(t), details(u)]
    return {"seed": 72437, "by_transposition_count": sizes, "witness": witness}


def antipodal_involutions():
    """Exhaust the 2^8 maps that independently fix or swap each antipodal pair."""
    states = range(16)
    maps = []
    for mask in range(1 << 8):
        table = tuple(x ^ (15 if mask & (1 << min(x, x ^ 15)) else 0) for x in states)
        if strongly_connected(table) and not is_affine(table):
            maps.append(table)
    first = next(t for t in maps if sum(x != t[x] for x in states) == 2)
    second = tuple(y ^ 15 for y in first)
    assert second in maps and signature(first) == signature(second)
    assert cycle_type(first) != cycle_type(second)
    groups = defaultdict(lambda: defaultdict(set))
    for t in maps:
        groups[signature(t)][canonical_arcs(edges(t), 4)].add(cycle_type(t))
    return {"maps_examined": 256, "nonlinear_strongly_connected": len(maps),
            "profiles": len(groups),
            "multiple_graph_types": sum(len(g) > 1 for g in groups.values()),
            "multiple_cycle_types": sum(len(set().union(*g.values())) > 1 for g in groups.values()),
            "multiple_both": sum(len(g) > 1 and len(set().union(*g.values())) > 1 for g in groups.values()),
            "witness": [details(first), details(second)]}


def rank_move_components(members, *, single_bit):
    """Return components with inversion and the specified invertible diagonal moves."""
    n = len(members[0])
    members = set(map(tuple, members))
    root = {m: m for m in members}
    diagonals = {}

    def find(matrix):
        while root[matrix] != matrix:
            root[matrix] = root[root[matrix]]
            matrix = root[matrix]
        return matrix

    def join(left, right):
        root[find(left)] = find(right)

    for matrix in sorted(members):
        if single_bit:
            for i in range(n):
                neighbor = matrix[:i] + (matrix[i] ^ (1 << i),) + matrix[i + 1:]
                if neighbor in members:
                    join(matrix, neighbor)
        else:
            loopless = tuple(row & ~(1 << i) for i, row in enumerate(matrix))
            join(matrix, diagonals.setdefault(loopless, matrix))
        inverse_map = {}
        for x in range(1 << n):
            y = sum(((row & x).bit_count() % 2) << i for i,row in enumerate(matrix))
            inverse_map[y] = x
        inverse_rows = tuple(sum(((inverse_map[1 << j] >> i) & 1) << j for j in range(n))
                             for i in range(n))
        join(matrix, inverse_rows)
    components = defaultdict(set)
    for matrix in members:
        components[find(matrix)].add(matrix)
    return [frozenset(component) for component in components.values()]
