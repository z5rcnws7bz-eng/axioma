import unittest

from experiments.boolean_networks.campaign import F, G
from experiments.boolean_networks.core import (attractors, conditional_mi, edges, entropy, graph_key,
                                               iterate, signature, tables, total_correlation)
from experiments.boolean_networks.search import search
from verification.exact.check import basins, signatures
from verification.symbolic.affine import verify_affine


class ExactTests(unittest.TestCase):
    def test_every_small_map_against_independent_checker(self):
        for n in (1, 2):
            for table in tables(n, "unrestricted"):
                self.assertEqual(signature(table), signatures(table))
                self.assertEqual(dict(attractors(table)), basins(table))

    def test_entropy_and_conditional_parity(self):
        a = (0, 1, 0, 1)
        b = (0, 0, 1, 1)
        parity = tuple(x ^ y for x, y in zip(a, b))
        self.assertEqual(entropy(a), 16)
        self.assertEqual(conditional_mi(a, parity, b), 16)
        self.assertEqual(total_correlation((a, b, parity)), 16)

    def test_reversible_witness_and_lag(self):
        self.assertEqual(signature(F), signature(G))
        self.assertNotEqual(graph_key(F), graph_key(G))
        self.assertEqual(len(edges(F)), 4)
        self.assertEqual(len(edges(G)), 5)
        self.assertNotEqual(signature(iterate(F, 2)), signature(iterate(G, 2)))
        self.assertEqual(len(verify_affine(F, G)), 2)

    def test_none_of_three_vectors_redundant_for_unrestricted_two_bits(self):
        for excluded, (f, g) in enumerate([
            ((0,0,0,3),(0,0,1,2)), ((0,0,1,1),(0,1,1,0)), ((0,1,0,1),(0,1,1,0))
        ]):
            left, right = signatures(f), signatures(g)
            self.assertEqual([i for i in range(3) if left[i] != right[i]], [excluded])

    def test_exhaustive_n2_census(self):
        r = search(2, "unrestricted", 10)
        self.assertEqual((r["maps"], r["signature_classes"], r["graph_classes"], r["dynamic_classes"]),
                         (256, 21, 10, 19))

    def test_reversible_all_lag_product_family(self):
        from experiments.boolean_networks.temporal import P, Q, verify_period_three
        proof = verify_period_three()
        self.assertEqual([len(g) for g in proof["graphs"]], [9, 8])
        left = tuple(P[x & 7] | (x & 8) for x in range(16))
        right = tuple(Q[x & 7] | ((x ^ 8) & 8) for x in range(16))
        self.assertEqual(len(set(left)), 16)
        self.assertEqual(len(set(right)), 16)
        self.assertEqual(iterate(left, 6), tuple(range(16)))
        self.assertEqual(iterate(right, 6), tuple(range(16)))
        for lag in range(1, 7):
            self.assertEqual(signatures(iterate(left, lag)), signatures(iterate(right, lag)))
        self.assertEqual([sum(x == t[x] for x in range(16)) for t in (left, right)], [4, 0])
