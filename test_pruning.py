import unittest
from itertools import combinations, product
from coverage_audit import cover, outputs


class PruningTests(unittest.TestCase):
    def compare(self, task, rows):
        variants = outputs(rows, task)[1]
        for size in range(4):
            for keys in combinations(variants, size):
                trace = []
                actual = cover(task, rows, set(keys), trace=trace)
                expected = cover(task, rows, set(keys), exhaustive=True)
                self.assertEqual(actual, expected, (rows, keys))
                if task == "SP-02":
                    self.assertLessEqual(len(trace), 6)

    def test_histories(self):
        for scores in product((59, 60), repeat=6):
            self.compare("SP-02", [list(r) for r in zip("CABABC", scores)])

    def test_orders(self):
        for amounts in product((0, 1, 500), repeat=3):
            self.compare("SP-01", [[str(i), c, "u", x]
                                   for i, (c, x) in enumerate(zip("ABA", amounts))])
