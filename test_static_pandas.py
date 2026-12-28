"""Only repository-owned literal examples are run against Pandas."""
import unittest
from demo import example
from pandas_static import analyze


class PandasExamples(unittest.TestCase):
    def test_examples(self):
        try:
            import pandas as pd
        except ImportError:
            self.skipTest("optional pandas reference")
        for name in ("orders", "exams"):
            data = example(name)
            df = pd.DataFrame(data["before"] + [data["edit"]["row"]], columns=data["columns"])
            if name == "orders":
                samples = [
                    ('df.groupby("channel")["amountFen"].mean()', df.groupby("channel")["amountFen"].mean()),
                    ('df.groupby("channel")["amountFen"].agg("mean")', df.groupby("channel")["amountFen"].agg("mean")),
                    ('df.groupby("channel")["amountFen"].sum() / df.groupby("channel")["amountFen"].count()',
                     df.groupby("channel")["amountFen"].sum() / df.groupby("channel")["amountFen"].count()),
                    ('df.groupby("channel")["amountFen"].sum() / df.groupby("channel")["buyerId"].nunique()',
                     df.groupby("channel")["amountFen"].sum() / df.groupby("channel")["buyerId"].nunique()),
                    ('df.groupby(["channel", "buyerId"])["amountFen"].sum().groupby(level=0).mean()',
                     df.groupby(["channel", "buyerId"])["amountFen"].sum().groupby(level=0).mean()),
                    ('df.groupby(["channel", "buyerId"])["amountFen"].sum().groupby(level="channel").mean()',
                     df.groupby(["channel", "buyerId"])["amountFen"].sum().groupby(level="channel").mean())]
            else:
                samples = [
                    ('(df["score"] >= 60).mean()', (df["score"] >= 60).mean()),
                    ('df["score"].ge(60).mean()', df["score"].ge(60).mean()),
                    ('(df.groupby("studentId")["score"].max() >= 60).mean()',
                     (df.groupby("studentId")["score"].max() >= 60).mean()),
                    ('df.groupby("studentId")["score"].max().ge(60).mean()',
                     df.groupby("studentId")["score"].max().ge(60).mean())]
            for code, actual in samples:
                with self.subTest(code=code):
                    value = analyze(code, data)["evaluation"]["candidateValue"]
                    if name == "orders":
                        for key, (n, d) in value.items():
                            self.assertAlmostEqual(actual[key], n/d)
                    else:
                        self.assertAlmostEqual(actual, value[0]/value[1])
