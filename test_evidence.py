import unittest
from demo import example
from pandas_static import analyze, PATTERNS
from test_flow import RATIO, PER_ORDER, PASS, TOTALS


class EvidenceTests(unittest.TestCase):
    def test_slice(self):
        source = ('\nunused = df["score"]\n' + PER_ORDER.replace("denominator =", "数量 =")
                  .replace("result =", "denominator = 数量\nresult ="))
        e = analyze(source, example("orders"), reveal=True)["evidence"]
        self.assertEqual(e["start"], [6, 5])
        self.assertEqual(e["expression"], "amount.count()")
        self.assertEqual([s["line"] for s in e["steps"]], list(range(3, 9)))
        self.assertTrue(e["editDifferent"])
        self.assertFalse(e["beforeDifferent"])

    def test_reverse(self):
        for src, name, rule, expr in [
                (PASS, "exams", "pass_per_attempt", 'students["score"].max()'),
                (TOTALS, "orders", "mean_per_order", 'g["amountFen"].agg("sum")'),
                (RATIO, "orders", "mean_per_order", 'g["buyerId"].nunique()')]:
            data = example(name)
            data["target"] = rule
            self.assertEqual(analyze(src, data, reveal=True)["evidence"]["expression"], expr)

    def test_visibility(self):
        data = example("orders")
        self.assertNotIn("evidence", analyze(PER_ORDER, data))
        self.assertNotIn("evidence", analyze(RATIO, data, reveal=True))
        data["edit"]["row"][2] = "005"
        self.assertFalse(analyze(PER_ORDER, data, reveal=True)["evidence"]["editDifferent"])
        data.pop("target")
        self.assertNotIn("evidence", analyze(PER_ORDER, data, reveal=True))

    def test_spans(self):
        for (task, rule), expressions in PATTERNS.items():
            data = example("orders" if task == "SP-01" else "exams")
            if data["target"] == rule:
                data["target"] = data["candidate"]
            for expr in expressions:
                src = "\r\n  result = (" + expr.replace(".", "\r\n .") + ")"
                e = analyze(src, data, reveal=True)["evidence"]
                a, b = e["start"], e["end"]
                lines = src.splitlines()[a[0]-1:b[0]]
                lines[-1] = lines[-1][:b[1]]
                lines[0] = lines[0][a[1]:]
                self.assertEqual("\n".join(lines), e["expression"].replace("\r\n", "\n"))
