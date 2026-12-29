import unittest
from fractions import Fraction
from itertools import product
from budget import Budget
from diagnosis import Planner
from demo import example
from hypotheses import build


class BudgetTests(unittest.TestCase):
    def test_exhaustive(self):
        # Enumerate every depth-two policy, including stopping on either branch.
        p = Planner([["A", 100], ["B", 100]], depth=2)
        def all_costs(group, left):
            n = len(group)
            yield (n*n, -int(n==1), 0)
            for edits, sig in p.pool:
                k = len(edits)
                if k > left:
                    continue
                children = [[i for i in group if sig[i] == v] for v in {sig[i] for i in group}]
                for outcomes in product(*(all_costs(g, left-k) for g in children)):
                    a, b, c = map(sum, zip(*outcomes))
                    yield a, b, c+n*k
        for budget in range(3):
            self.assertEqual(Budget(p,budget).solve(p.all,budget)[:3], min(all_costs(p.all,budget)))

    def test_limits(self):
        p = Planner(example("exams")["before"])
        for n in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                Budget(p,n)
        self.assertEqual(Budget(p,0).next_test(Fraction(2,3))["status"], "budget_limited")
        self.assertEqual(Budget(p).next_test(Fraction(1,9))["status"], "unmodeled")
        with self.assertRaises(ValueError):
            Budget(p,0).next_test(Fraction(2,3), [0])

    def test_policy(self):
        p = build('df.groupby("studentId")["score"].max().ge(60).mean()', example("exams")["before"])
        scores = [Budget(p,k).solve(p.all,k) for k in range(4)]
        self.assertEqual([x[0] for x in scores], sorted([x[0] for x in scores], reverse=True))
        self.assertLessEqual(scores[-1][:3], Budget(p,3,greedy=True).solve(p.all,3)[:3])
