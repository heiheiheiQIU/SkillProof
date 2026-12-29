import unittest
from budget import Budget
from experiments.limits import ceiling
from hypotheses import generate, build
from structural import BASIC, Structural, apply


class StructuralTests(unittest.TestCase):
    def test_blind_pair(self):
        rows = [["0",63],["0",60],["1",48],["1",3]]
        src = 'df.groupby("studentId")["score"].mean().ge(90).mean()'
        p = build(src, rows, "inverse")
        old = Structural(p, rows, generate(src), BASIC)
        new = Structural(p, rows, generate(src))
        self.assertEqual(ceiling(old, old.base), 6)
        self.assertEqual(ceiling(new, new.base), 8)
        pair = (0, new.labels.index("median>=90"))
        self.assertIsNone(Budget(new,2).solve(pair,2)[3])
        j = Budget(new,3).solve(pair,3)[3]
        self.assertEqual(new.pool[j][0][0]["op"], "median_probe")

    def test_operations(self):
        rows = [["A",30],["B",80],["A",70]]
        self.assertEqual(apply(rows,[dict(op="swap",index=i) for i in (0,2)]), rows[::-1])
        self.assertEqual(apply(rows,[dict(op="prepend",row=["A",90])])[0], ["A",90])
        self.assertEqual(rows[0], ["A",30])

    def test_tie_explanation(self):
        rows = [["new0",80],["B",40]]
        src = 'df.groupby("studentId")["score"].first().ge(60).mean()'
        p = Structural(build(src, rows, "inverse"), rows, generate(src))
        answers = []
        policy = Budget(p,4,unique_first=True)
        for _ in range(4):
            state = policy.next_test(p.base[0], answers)
            if state["status"] != "query":
                break
            if p.explain(state)["breaksAppendTies"]:
                return
            answers.append(p.original.predict(apply(rows, state["edits"]))[0])
        self.fail("expected a separating structural probe")
