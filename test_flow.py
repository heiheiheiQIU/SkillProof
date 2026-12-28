import unittest

from demo import example
from pandas_static import analyze, recognize
from skillproof import BUYER, ORDER, STUDENT, ATTEMPT

TOTALS = """g = df.groupby(["channel", "buyerId"])
totals = g["amountFen"].agg("sum")
result = totals.groupby(level="channel").mean()"""
RATIO = """g = df.groupby("channel")
amount = g["amountFen"]
numerator = amount.sum()
denominator = g["buyerId"].nunique()
result = numerator / denominator"""
PER_ORDER = RATIO.replace('g["buyerId"].nunique()', 'amount.count()')
PASS = """students = df.groupby("studentId")
scores = students["score"].max()
flags = scores >= 60
result = flags.mean()"""
RAW = """s = df["score"]
flags = s.ge(60)
flags.mean()"""


class FlowTests(unittest.TestCase):
    def test_units(self):
        for source, rule in [(TOTALS, BUYER), (RATIO, BUYER), (PER_ORDER, ORDER),
                             (PASS, STUDENT), (RAW, ATTEMPT)]:
            self.assertEqual(recognize(source)["candidate"], rule)
        self.assertTrue(analyze(PER_ORDER, example("orders"), reveal=True)
                        ["evaluation"]["rankingReversed"])

    def test_reject(self):
        for code in [TOTALS.replace('level="channel"', 'level=1'),
                     TOTALS.replace('level="channel"', 'level=False'),
                     TOTALS.replace('"sum"', '"mean"'),
                     'df = df\n' + PASS, 'scores = df["score"]\n' + PASS,
                     PASS.replace("60", "59"), PASS.replace("max()", "min()"),
                     PASS.replace("students =", "other ="), 'x = unknown()\n' + RAW,
                     RATIO.replace("nunique()", "count()"),
                     RATIO.replace("numerator / denominator", "denominator / numerator"),
                     ''.join(f'x{i} = df\n' for i in range(16)) + RAW]:
            with self.subTest(code=code):
                self.assertEqual(recognize(code)["status"], "unsupported")

    def test_pandas(self):
        try:
            import pandas as pd
        except ImportError:
            self.skipTest("optional pandas reference")
        orders = example("orders")
        exams = example("exams")
        for amount in (1, 500, 1000, 4000, 10000):
            orders["edit"]["row"][-1] = amount
            df = pd.DataFrame(orders["before"] + [orders["edit"]["row"]], columns=orders["columns"])
            totals = df.groupby(["channel", "buyerId"])["amountFen"].agg("sum")
            g = df.groupby("channel")
            num = g["amountFen"].sum()
            for source, values in [(TOTALS, totals.groupby(level="channel").mean()),
                                   (RATIO, num / g["buyerId"].nunique()),
                                   (PER_ORDER, num / g["amountFen"].count())]:
                out = analyze(source, orders)["evaluation"]["candidateValue"]
                for channel, (n, d) in out.items():
                    self.assertAlmostEqual(values[channel], n/d)
        for score in (0, 59, 60, 100):
            exams["edit"]["row"][-1] = score
            df = pd.DataFrame(exams["before"] + [exams["edit"]["row"]], columns=exams["columns"])
            best = df.groupby("studentId")["score"].max()
            for source, value in [(PASS, (best >= 60).mean()), (RAW, df["score"].ge(60).mean())]:
                n, d = analyze(source, exams)["evaluation"]["candidateValue"]
                self.assertAlmostEqual(value, n/d)
