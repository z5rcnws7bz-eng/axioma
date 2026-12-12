"""Independent checker. Uses count-form KL products and a separate graph and orbit algorithm."""
from collections import Counter
from fractions import Fraction
from itertools import permutations
from math import prod


def information(rows):
    joint = Counter(rows)
    left = Counter(a for a, _ in rows)
    right = Counter(b for _, b in rows)
    return prod((Fraction(c * len(rows), left[a] * right[b]) ** c
                 for (a, b), c in joint.items()), start=Fraction(1))


def signatures(table):
    n = len(table).bit_length() - 1
    u = [[int(d) for d in f"{i:0{n}b}"[::-1]] for i in range(len(table))]
    y = [u[i] for i in table]
    result = [], [], []
    for i in range(1, len(table) - 1):
        a = [k for k in range(n) if (i >> k) % 2]
        b = [k for k in range(n) if k not in a]

        def proj(rows, cols):
            return [tuple(row[k] for k in cols) for row in rows]

        xa, xb, ya, yb = proj(u, a), proj(u, b), proj(y, a), proj(y, b)
        if i < len(table) - 1 - i:
            result[0].append(information(list(zip(ya, yb))))
        result[1].append(information(list(zip(xa, yb))))
        result[2].append(prod(information([(x, y) for x, y, z in zip(xa, yb, xb) if z == key])
                              for key in set(xb)))
    return tuple(tuple(cell) for cell in result)


def graph(table):
    arcset = set()
    for a in range(len(table)):
        for b in range(a):
            delta = a ^ b
            if delta.bit_count() == 1:
                for j in range(len(table).bit_length() - 1):
                    if (table[a] >> j) % 2 != (table[b] >> j) % 2:
                        arcset.add((delta.bit_length() - 1, j))
    return arcset


def graph_isomorphic(left, right):
    return any({(p[i], p[j]) for i, j in graph(left)} == graph(right)
               for p in permutations(range(len(left).bit_length() - 1)))


def basins(table):
    census = Counter()
    for x in range(len(table)):
        visited = []
        while x not in visited:
            visited.append(x)
            x = table[x]
        cycle = visited[visited.index(x):]
        pivot = cycle.index(min(cycle))
        census[tuple(cycle[pivot:] + cycle[:pivot])] += 1
    return census


def conjugate(left, right):
    if len(left) > 8:
        raise ValueError("independent brute-force checker limited to eight states")
    if sorted(map(len, basins(left))) != sorted(map(len, basins(right))):
        return False
    return any(all(p[left[x]] == right[p[x]] for x in range(len(left)))
               for p in permutations(range(len(left))))


def verify(results):
    witnesses = 0
    for result in results:
        for name, (a, b) in result["witnesses"].items():
            x, y = a["table"], b["table"]
            if x == y or signatures(x) != signatures(y):
                raise ValueError(f"not a collision: {name}")
            for record in (a, b):
                if set(map(tuple, record["edges"])) != graph(record["table"]):
                    raise ValueError("incorrect graph")
                if {tuple(c): s for c, s in record["attractors"]} != basins(record["table"]):
                    raise ValueError("incorrect basin")
            if name in ("different_graph", "different_graph_and_dynamics") and graph_isomorphic(x, y):
                raise ValueError("graphs are isomorphic")
            if name == "different_graph_and_dynamics" and conjugate(x, y):
                raise ValueError("systems are conjugate")
            if name == "different_attractors":
                if sorted((len(c), s) for c,s in basins(x).items()) == sorted((len(c), s) for c,s in basins(y).items()):
                    raise ValueError("attractor profiles agree")
            if name == "lag2_separates" and signatures([x[i] for i in x]) == signatures([y[i] for i in y]):
                raise ValueError("lag two fails to separate")
            witnesses += 1
    return witnesses
