"""Exact finite Boolean networks. Coordinate i is bit i (least significant first)."""
from collections import Counter
from fractions import Fraction
from itertools import permutations, product
from math import log2, prod


def entropy(values):
    """Return R=2**(N H) as a rational for N equally weighted rows."""
    counts = Counter(values)
    n = counts.total()
    if not n:
        raise ValueError("empty empirical distribution")
    return Fraction(n**n, prod(c**c for c in counts.values()))


def in_bits(value, sample_size):
    return (log2(value.numerator) - log2(value.denominator)) / sample_size


def mutual_info(x, y):
    return entropy(x) * entropy(y) / entropy(zip(x, y, strict=True))


def conditional_mi(x, y, z):
    return (entropy(zip(x, z, strict=True)) * entropy(zip(y, z, strict=True))
            / (entropy(z) * entropy(zip(x, y, z, strict=True))))


def total_correlation(columns):
    return prod(map(entropy, columns)) / entropy(zip(*columns, strict=True))


def signature(table):
    full = len(table) - 1
    x = {mask: tuple(i & mask for i in range(len(table))) for mask in range(1, full)}
    y = {mask: tuple(i & mask for i in table) for mask in x}
    h = {mask: entropy(col) for mask, col in y.items()}
    joint_output = entropy(table)
    s1, s2, s3 = [], [], []
    for a in x:
        b = full ^ a
        if a < b:
            s1.append(h[a] * h[b] / joint_output)
        s2.append(mutual_info(x[a], y[b]))
        # F is deterministic, so I(X_A;Y_B | X_B)=H(Y_B | X_B).
        s3.append(entropy(zip(y[b], x[b])) / entropy(x[b]))
    return tuple(s1), tuple(s2), tuple(s3)


def phi(table):
    s1 = signature(table)[0]
    return min(s1) if s1 else None


def edges(table):
    n = len(table).bit_length() - 1
    return tuple((i, j) for i in range(n) for j in range(n)
                 if any((table[x] ^ table[x ^ (1 << i)]) & (1 << j)
                        for x in range(len(table)) if not x & (1 << i)))


def transition_matrix(table):
    if len(table) > 256:
        raise ValueError("dense transition matrix exceeds 256 states")
    return tuple(tuple(int(y == target) for y in range(len(table))) for target in table)


def attractors(table):
    basins = Counter()
    owner = {}
    for start in range(len(table)):
        path = {}
        x = start
        while x not in path and x not in owner:
            path[x] = len(path)
            x = table[x]
        if x in owner:
            cycle = owner[x]
        else:
            tail = tuple(path)[path[x]:]
            i = tail.index(min(tail))
            cycle = tail[i:] + tail[:i]
        owner.update(dict.fromkeys(path, cycle))
        basins[cycle] += len(path)
    return tuple(sorted(basins.items()))


def dynamical_key(table):
    """Functional-digraph isomorphism, including rooted in-trees at cycle nodes."""
    cycles = attractors(table)
    on_cycle = {x for cycle, _ in cycles for x in cycle}
    children = [[] for _ in table]
    for x, y in enumerate(table):
        if x not in on_cycle:
            children[y].append(x)

    def tree(x):
        return tuple(sorted(tree(y) for y in children[x]))

    keys = []
    for cycle, _ in cycles:
        seq = tuple(map(tree, cycle))
        keys.append(min(seq[i:] + seq[:i] for i in range(len(seq))))
    return tuple(sorted(keys))


def graph_key(table):
    n = len(table).bit_length() - 1
    graph = edges(table)
    return min(tuple(sorted((p[i], p[j]) for i, j in graph))
               for p in permutations(range(n)))


def cube_key(table):
    n = len(table).bit_length() - 1
    keys = []
    for p in permutations(range(n)):
        states = [sum(((x >> i) & 1) << j for i, j in enumerate(p))
                  for x in range(len(table))]
        for c in range(len(table)):
            image = [0] * len(table)
            for x, y in enumerate(table):
                image[states[x] ^ c] = states[y] ^ c
            keys.append(tuple(image))
    return min(keys)


def iterate(table, lag):
    if lag < 0:
        raise ValueError("negative lag")
    result = tuple(range(len(table)))
    power = tuple(table)
    while lag:
        if lag & 1:
            result = tuple(power[x] for x in result)
        power = tuple(power[x] for x in power)
        lag >>= 1
    return result


def tables(n, kind):
    size = 1 << n
    match kind:
        case "unrestricted":
            yield from product(range(size), repeat=size)
        case "reversible":
            yield from permutations(range(size))
        case "linear" | "affine":
            for rows in product(range(size), repeat=n):
                linear = tuple(sum(((x & row).bit_count() % 2) << i
                                   for i, row in enumerate(rows)) for x in range(size))
                for b in range(size if kind == "affine" else 1):
                    yield tuple(x ^ b for x in linear)
        case _:
            raise ValueError(f"unknown family {kind}")
