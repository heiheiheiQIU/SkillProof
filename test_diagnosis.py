from fractions import Fraction
from itertools import permutations
import unittest
from diagnosis import LABELS, Planner
from demo import example
from experiments.diagnostic_eval import replay


class DiagnosisTests(unittest.TestCase):
    def test_default(self):
        p = Planner(example("exams")["before"])
        self.assertEqual(p.next_test(Fraction(2, 3))["edits"], [["A", 0]])
        self.assertEqual(p.next_test(Fraction(2, 3), [Fraction(1, 2)])["remaining"],
                         ["pass_per_attempt"])
        self.assertEqual(p.next_test(Fraction(2, 3), [Fraction(1, 7)])["status"], "unmodeled")

    def test_budget(self):
        rows = [["A", 80], ["B", 60]]
        p = Planner(rows, depth=1)
        self.assertEqual(replay(p, rows, 0)[1], "indistinguishable")
        with self.assertRaises(ValueError):
            Planner(rows, 4)

    def test_fixed_against_permutations(self):
        rows = [["A", 0], ["B", 0]]
        p = Planner(rows)
        initial = [{k for k in p.all if any(s[i]!=s[k] for _, s in p.pool)} for i in p.all]
        def cost(order):
            total = 0
            for i in p.all:
                rivals = initial[i]
                for j in order:
                    if not rivals:
                        break
                    edits, sig = p.pool[j]
                    total += len(edits)
                    rivals = {k for k in rivals if sig[k] == sig[i]}
            return total
        adaptive, fixed = p.costs(0)
        self.assertEqual(fixed * len(LABELS), min(map(cost, permutations(range(len(p.pool))))))
        self.assertLess(adaptive, fixed)
