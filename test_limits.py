from fractions import Fraction
from itertools import product
import unittest

from budget import Budget
from demo import example
from experiments.budget_eval import oracle
from experiments.limits import ceiling, counts
from hypotheses import build, generate

SRC = 'df.groupby("studentId")["score"].first().ge(60).mean()'


class LimitTests(unittest.TestCase):
    def test_fresh(self):
        rows = [["new0", 80], ["B", 70], ["C", 40]]
        p = build(SRC, rows, "inverse")
        q = build(SRC, rows, "inverse", allow_new=True)
        self.assertLess(ceiling(p, p.base), ceiling(q, q.base))
        self.assertEqual(ceiling(q, q.base), 8)
        self.assertTrue(any(edits[0][0] == "new1" for edits, _ in q.pool))
        self.assertEqual(counts(q, q.base)[-2], 8)

    def test_independent_people(self):
        rows = example("exams")["before"]
        for spec in generate(SRC):
            def rate(extra):
                return oracle(rows + extra, *spec)
            for a, b in product((0,59,60,100), repeat=2):
                x, y = [["A", a]], [["B", b]]
                self.assertEqual(rate(x+y), rate(x)+rate(y)-rate([]))

    def test_unique_priority(self):
        p = build(SRC, example("exams")["before"], "inverse", allow_new=True)
        policy = Budget(p, 3, unique_first=True)
        for i in p.all:
            answers = []
            for _ in range(4):
                state = policy.next_test(p.base[i], answers)
                self.assertIn(p.labels[i], state["remaining"])
                if state["status"] != "query":
                    break
                answers.append(next(Fraction(v) for v, labels in state["branches"].items()
                                    if p.labels[i] in labels))
            self.assertNotEqual(state["status"], "query")
