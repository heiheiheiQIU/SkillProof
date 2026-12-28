import unittest
from demo import example
from pandas_static import analyze, recognize, PATTERNS
from skillproof import evaluate


class StaticTests(unittest.TestCase):
    def test_templates(self):
        for (task, candidate), expressions in PATTERNS.items():
            data = example("orders" if task == "SP-01" else "exams")
            data.pop("candidate")
            for expr in expressions:
                with self.subTest(expr=expr):
                    result = analyze("result = (" + expr.replace('"', "'") + ") # test", data)
                    self.assertEqual(result["evaluation"], evaluate({**data, "candidate": candidate}))
                    self.assertNotIn("candidate", data)
                    self.assertEqual(result["recognition"]["candidate"], candidate)

    def test_rejections(self):
        for code in ['df["score"].ge(61).mean()', 'df["score"].ge(60).mean(skipna=False)',
                     'df["score"].ge(60).mean(); print(1)', 'import pandas',
                     'df.groupby("buyerId")["amountFen"].mean()', 'f()',
                     'df[df.score > 0]["score"].ge(60).mean()', 'result.x = 2']:
            self.assertEqual(recognize(code)["status"], "unsupported")
        for code in (None, "", "(", "x"*2049, "\x00"):
            self.assertEqual(recognize(code)["status"], "invalid")

    def test_pipeline(self):
        src = 'df.groupby("channel")["amountFen"].mean()'
        self.assertEqual(analyze(src, example("exams"))["reason"], "task_mismatch")
        data = example("orders")
        data["candidate"] = data["target"]
        result = analyze(src, data, reveal=True)["evaluation"]
        self.assertTrue(result["rankingReversed"])
        self.assertIsNotNone(result["suggestedRow"])
        self.assertEqual(data["candidate"], data["target"])
        data.pop("target")
        self.assertEqual(analyze(src, data)["evaluation"]["status"], "ambiguous")
