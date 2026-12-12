"""SymPy check of GF(2) affine-rank formulas, independent of entropy calculations."""
from fractions import Fraction

from sympy import GF
from sympy.polys.matrices import DM


def rank(matrix, rows, cols):
    values = [[matrix[i][j] for j in cols] for i in rows]
    if not rows or not cols:
        return 0
    return DM(values, GF(2)).rank()


def ranks(table):
    n = len(table).bit_length() - 1
    coords = tuple(range(n))
    constant = table[0]
    matrix = [[((table[1 << j] ^ constant) >> i) & 1 for j in coords] for i in coords]
    for x, y in enumerate(table):
        predicted = constant ^ sum((sum(row[j] * ((x >> j) & 1) for j in coords) % 2) << i
                                   for i, row in enumerate(matrix))
        if predicted != y:
            raise ValueError("not affine")
    whole = rank(matrix, coords, coords)
    s1, s2, s3 = [], [], []
    for a_mask in range(1, len(table)-1):
        a = tuple(i for i in coords if a_mask & (1 << i))
        b = tuple(i for i in coords if i not in a)
        rb = rank(matrix, b, coords)
        if a_mask < len(table) - 1 - a_mask:
            s1.append(rank(matrix, a, coords) + rb - whole)
        s2.append(rb - rank(matrix, b, b))
        s3.append(rank(matrix, b, a))
    return matrix, whole, (s1, s2, s3)


def verify_affine(left, right):
    from experiments.boolean_networks.core import signature

    results = []
    for table in (left, right):
        matrix, whole, sig = ranks(table)
        expected = tuple(tuple(Fraction(2 ** (len(table) * k)) for k in group) for group in sig)
        if expected != signature(table):
            raise ValueError("symbolic and exact signatures differ")
        results.append({"matrix": matrix, "rank": whole, "signature_bits": sig})
    if results[0]["signature_bits"] != results[1]["signature_bits"]:
        raise ValueError("affine witnesses differ")
    return results
