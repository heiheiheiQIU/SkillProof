import unittest

from demo import example
from pandas_static import analyze, recognize, _recognize
from pandas_repair import _check


class EquivalenceTests(unittest.TestCase):
    def test_near_misses(self):
        for code in [
            'df.groupby(["buyerId","channel"]).amountFen.sum().groupby(level=0).mean()',
            'df.groupby("channel", sort=0).amountFen.mean()',
            'df.groupby("channel", as_index=False).amountFen.mean()',
            'df.groupby("channel").amountFen.sum()/df.groupby("channel").amountFen.nunique()',
            'df.groupby("channel").__class__.mean()',
            '(df.score > 60).mean()', '(df.score >= 59).mean()',
            'df.score.ge(60).groupby(df.score).any().mean()',
            'df.score.ge(60).groupby(df.studentId).all().mean()',
        ]:
            with self.subTest(code=code):
                self.assertEqual(recognize(code)["status"], "unsupported")

    def test_duplicate_order(self):
        data = example("orders")
        data["edit"]["row"][0] = data["before"][0][0]
        code = 'g=df.groupby("channel")\nresult=g.amountFen.sum()/g.orderId.nunique()'
        self.assertEqual(analyze(code, data)["evaluation"]["status"], "invalid")

    def test_pandas_equivalence(self):
        try:
            import pandas as pd
        except ImportError:
            self.skipTest("optional pandas reference")
        df = pd.DataFrame([["o1","B","x",90], ["o2","A","x",5], ["o3","A","x",7],
                           ["o4","A","z",8]], columns=example("orders")["columns"])
        g = df.groupby("channel", sort=False)
        cases = [
            ('df.groupby(["buyerId","channel"]).amountFen.sum().groupby(level=1).mean()',
             df.groupby(["buyerId","channel"]).amountFen.sum().groupby(level=1).mean()),
            ('g=df.groupby("channel",sort=False)\nresult=g.amountFen.sum()/g.orderId.nunique()',
             g.amountFen.sum()/g.orderId.nunique())]
        for src, expected in cases:
            ctx = {}
            self.assertEqual(_recognize(src, ctx)["status"], "recognized")
            self.assertTrue(_check(ctx["statements"], df, expected.to_dict()))
            r = analyze(src, example("orders"))["evaluation"]
            self.assertEqual(r["status"], "distinguished" if "orderId" in src else "same_on_input")
        df = pd.DataFrame([["x",60], ["x",0], ["y",59]], columns=["studentId","score"])
        for src, actual in [
            ('f=df.score.ge(60)\nids=df.studentId\nresult=f.groupby(ids).any().mean()',
             df.score.ge(60).groupby(df.studentId).any().mean()),
            ('(df.groupby("studentId").score.max()>59).mean()',
             (df.groupby("studentId").score.max()>59).mean())]:
            ctx = {}
            self.assertEqual(_recognize(src, ctx)["candidate"], "pass_per_student")
            self.assertEqual(actual, 0.5)
            self.assertTrue(_check(ctx["statements"], df, actual))
