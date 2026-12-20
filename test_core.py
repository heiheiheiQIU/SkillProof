import unittest
from copy import deepcopy
from random import Random

from demo import example, baseline_checks
from skillproof import evaluate, metrics, BUYER, ORDER, STUDENT, ATTEMPT

try:
    import pandas as pd
except ImportError:
    pd = None


class Core(unittest.TestCase):
    def test_original_and_replay(self):
        d = example("orders")
        self.assertEqual(baseline_checks(d), [True]*4)
        copy = deepcopy(d)
        self.assertNotIn("suggestedRow", evaluate(d))
        r = evaluate(d, reveal=True)
        self.assertEqual(d, copy)
        self.assertFalse(r["beforeDifferent"])
        self.assertEqual(r["candidateValue"]["A"], [22000, 3])
        self.assertEqual(r["targetValue"]["A"], [11000, 1])
        self.assertFalse(r["relation"]["holds"])
        self.assertTrue(r["replay"]["relation"]["holds"])
        self.assertEqual(r["replay"]["status"], "same_on_input")
        d["edit"]["row"] = r["suggestedRow"]
        self.assertTrue(evaluate(d)["rankingReversed"])

    def test_ties_and_boundaries(self):
        d = example("orders")
        for fen in [1, 500, 1000, 1001, 4000, 10499, 10500, 10501]:
            d["edit"]["row"][-1] = fen
            r = evaluate(d)
            self.assertEqual(r["rankingReversed"], 1000 < fen < 10500)
            self.assertEqual(r["targetRank"] == "tie", fen == 1000)
            self.assertEqual(r["candidateRank"] == "tie", fen == 10500)

    def test_new_user_and_reversed_goal(self):
        d = example("orders")
        d["edit"]["row"][2] = "003"
        self.assertEqual(evaluate(d)["status"], "same_on_input")
        d["target"] = ORDER
        self.assertIsNone(evaluate(d, reveal=True)["suggestedRow"])
        d["candidate"] = BUYER
        d["edit"]["row"][2] = "001"
        self.assertEqual(evaluate(d)["targetRank"], "B_above_A")

    def test_invalid(self):
        d = example("orders")
        for row in [None, [], ["o1","A","001",1], ["x","C","b",5],
                    ["x","A","b",True], ["x","A","b",-1]]:
            d["edit"]["row"] = row
            self.assertEqual(evaluate(d)["status"], "invalid")
        d = example("orders")
        self.assertEqual(evaluate({**d, "target": None})["status"], "ambiguous")
        self.assertEqual(evaluate({**d, "before": []})["status"], "insufficient")
        self.assertEqual(evaluate({**d, "taskId": "x"})["status"], "unsupported")

    def test_retake(self):
        d = example("exams")
        r = evaluate(d, reveal=True)
        self.assertEqual(r["targetValue"], [1, 1])
        self.assertEqual(r["candidateValue"], [3, 4])
        self.assertIsNone(r["relation"])
        d["edit"]["row"] = r["suggestedRow"]
        self.assertEqual(evaluate(d)["status"], "distinguished")
        d["edit"]["row"] = ["A", 40]
        r = evaluate(d, reveal=True)
        self.assertEqual(r["targetValue"], [2, 3])
        self.assertFalse(r["relation"]["holds"])
        self.assertTrue(r["replay"]["relation"]["holds"])

    @unittest.skipIf(pd is None, "optional pandas reference")
    def test_pandas_reference(self):
        rng = Random(42)
        for _ in range(60):
            orders = [[str(i), "AB"[i % 2], str(rng.randrange(4)), rng.randint(1, 50000)]
                      for i in range(rng.randint(2, 20))]
            v, _ = metrics(orders, "SP-01")
            df = pd.DataFrame(orders, columns=["id","channel","buyer","amount"])
            by_user = df.groupby(["channel","buyer"]).amount.sum().groupby(level=0).mean()
            for c in "AB":
                self.assertAlmostEqual(float(v[BUYER][c]), by_user[c])
                self.assertAlmostEqual(float(v[ORDER][c]), df.groupby("channel").amount.mean()[c])
            scores = [[str(rng.randrange(5)), rng.choice([0,59,60,100])] for _ in range(12)]
            v, _ = metrics(scores, "SP-02")
            df = pd.DataFrame(scores, columns=["id","score"])
            self.assertAlmostEqual(float(v[STUDENT]), (df.groupby("id").score.max() >= 60).mean())
            self.assertAlmostEqual(float(v[ATTEMPT]), (df.score >= 60).mean())
