import unittest
from fractions import Fraction
from itertools import product
from inverse import cutoff, representatives
from hypotheses import OPS, build, generate
from budget import Budget
from demo import example
from experiments.inverse_eval import signature


class InverseTests(unittest.TestCase):
    def test_cutoff(self):
        for n in range(1, 5):
            for history in product((0, 59, 60, 100), repeat=n):
                for op, fn in OPS.items():
                    for t in (0, 1, 60, 99, 100):
                        x = cutoff(history, op, t)
                        self.assertTrue(0 <= x <= 101)
                        if x:
                            self.assertLess(fn(history+(x-1,)), t)
                        if x <= 100:
                            self.assertGreaterEqual(fn(history+(x,)), t)

    def test_signatures(self):
        specs = generate('df.groupby("studentId")["score"].median().ge(60).mean()')
        prior = (79, 10, 99)
        expected = {signature(prior+x, specs) for x in product(range(101), repeat=2)}
        found = {signature(prior+x, specs) for x in representatives(prior, specs, 2)}
        self.assertEqual(expected, found)

    def test_full_pool_policy(self):
        src = 'df.groupby("studentId")["score"].max().ge(60).mean()'
        rows = example("exams")["before"]
        small = build(src, rows)
        exact = build(src, rows, "inverse")
        for key, (edits, _) in small.tests.items():
            self.assertLessEqual(len(exact.tests[key][0]), len(edits))
        for k in (1,2,3):
            self.assertLessEqual(Budget(exact,k).solve(exact.all,k)[:3],
                                 Budget(small,k).solve(small.all,k)[:3])
        self.assertEqual(Budget(exact).next_test(Fraction(2,3))["status"], "query")
