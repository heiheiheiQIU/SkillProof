import unittest
from fractions import Fraction
from hypotheses import build, generate
from demo import example

SRC = 'df.groupby("studentId")["score"].mean().ge(70).mean()'


class HypothesisTests(unittest.TestCase):
    def test_neighbors(self):
        specs = generate(SRC)
        self.assertEqual(len(set(specs)), 8)
        self.assertEqual(specs[0], ("mean", 70))
        for op, t in specs[1:]:
            self.assertEqual(int(op != "mean") + abs(t-70), 1)

    def test_reject(self):
        for src in [SRC.replace("70", "True"), SRC.replace("70", "0"),
                    SRC.replace("score", "other"), SRC + "+1", "f()"]:
            with self.assertRaises(ValueError):
                generate(src)

    def test_unknown(self):
        p = build(SRC, example("exams")["before"])
        self.assertEqual(p.next_test(Fraction(1,7))["status"], "unmodeled")
