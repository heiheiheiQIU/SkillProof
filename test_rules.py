import unittest
from demo import example
from pandas_static import analyze, recognize, _recognize
from pandas_repair import _check
from skillproof import evaluate, ATTEMPT
from stat_rules import RULES, MAX_ORDER, MEAN_SCORE, LAST_SCORE, compute

CODES = {
    MAX_ORDER: 'g=df.groupby(["buyerId","channel"])\nv=g.amountFen.agg("max")\nresult=v.groupby(level=1).mean()',
    MEAN_SCORE: 's=df.groupby("studentId").score.mean()\nresult=(s>=60).mean()',
    LAST_SCORE: 'g=df.groupby("studentId")["score"]\nx=g.last()\nresult=x.ge(60).mean()',
}


class RuleTests(unittest.TestCase):
    def test_pipeline(self):
        for key, code in CODES.items():
            data = example("orders" if key == MAX_ORDER else "exams")
            hidden = analyze(code, data)
            self.assertNotIn("counterexample", hidden)
            result = analyze(code, data, reveal=True, repair=True)
            self.assertEqual(result["recognition"]["candidate"], key)
            self.assertEqual(result["counterexample"]["status"], "distinguished")
            self.assertEqual(result["counterexample"]["reason"], key)
            self.assertIn(RULES[key].aggregation, result["evidence"]["expression"])
            self.assertTrue(result["repair"]["replacement"].endswith(RULES[key].correction + "()"))
            if key == LAST_SCORE:
                self.assertEqual(result["evaluation"]["status"], "same_on_input")
                self.assertFalse(result["evidence"]["editDifferent"])

    def test_guards(self):
        code = CODES[MEAN_SCORE].replace(">=60", ">59")
        self.assertEqual(recognize(code)["status"], "unsupported")
        d = example("exams")
        for key, target in [(MAX_ORDER, d["target"]), (LAST_SCORE, ATTEMPT)]:
            self.assertEqual(evaluate({**d, "candidate": key, "target": target})["status"], "unsupported")
        d.update(candidate=MEAN_SCORE, before=[["A", 59], ["A", 60]])
        r = evaluate(d, reveal=True)
        self.assertTrue(r["beforeDifferent"])
        self.assertIsNone(r["suggestedRow"])

    def test_pandas(self):
        try:
            import pandas as pd
        except ImportError:
            self.skipTest("optional pandas reference")
        for key, code in CODES.items():
            d = example("orders" if key == MAX_ORDER else "exams")
            ctx = {}
            _recognize(code, ctx)
            for value in (1, 59, 60, 100):
                row = ["q","A","001",value] if key == MAX_ORDER else ["A",value]
                rows = d["before"] + [row]
                df = pd.DataFrame(rows, columns=d["columns"])
                expected = compute(RULES[key], rows)
                self.assertTrue(_check(ctx["statements"], df, expected))
                if key == MAX_ORDER:
                    actual = df.groupby(["buyerId","channel"]).amountFen.max().groupby(level=1).mean()
                    self.assertEqual(actual.to_dict(), {k: float(v) for k,v in expected.items()})
                else:
                    group = df.groupby("studentId").score
                    actual = group.mean() if key == MEAN_SCORE else group.last()
                    self.assertAlmostEqual(actual.ge(60).mean(), float(expected))
            r = analyze(code, d, reveal=True, repair=True)
            self.assertEqual(r["repair"]["verification"]["status"], "passed")
