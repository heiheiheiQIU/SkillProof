import unittest
from fractions import Fraction
from challenge import diagnose, outcomes, probe
from demo import example
from structural import Structural, apply
from hypotheses import build, generate
from budget import Budget


class ChallengeTests(unittest.TestCase):
    def test_selection(self):
        rows = example("exams")["before"]
        label = "max>=60"
        history = [(rows, Fraction(2,3))]
        step = probe(rows, label, history, 1)
        self.assertEqual(step["method"], "active")
        self.assertEqual(len(step["edits"]), 1)
        table = apply(rows, step["edits"])
        self.assertEqual(step["expected"], outcomes(table, label)[0])
        history.append((table, step["expected"]))
        self.assertNotEqual(apply(rows, probe(rows,label,history,1)["edits"]), table)
        self.assertIsNone(probe(rows,label,history,0))

    def test_contradiction(self):
        rows = [["a",59],["b",59]]
        src = 'df.groupby("studentId")["score"].max().ge(60).mean()'
        p = Structural(build(src, rows, "inverse"), rows, generate(src))
        policy = Budget(p,4,unique_first=True)
        step = diagnose(policy, rows, Fraction(1))
        self.assertEqual(step["phase"], "challenge")
        result = diagnose(policy, rows, Fraction(1), [1-step["expected"]])
        self.assertEqual(result["status"], "contradicted")
        self.assertEqual(diagnose(Budget(p,0), rows, Fraction(1))["status"], "unchecked")
