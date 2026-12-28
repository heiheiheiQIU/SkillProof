import unittest
from demo import example
from experiments.order_eval import run
from order_boundary import search
from pandas_static import analyze
from skillproof import ORDER
from stat_rules import MAX_ORDER


class BoundaryTests(unittest.TestCase):
    def test_exhaustive(self):
        for key in (ORDER, MAX_ORDER):
            self.assertEqual(run(key)["tables"], 200)

    def test_default(self):
        data = example("orders")
        src = 'df.groupby("channel").amountFen.mean()'
        self.assertNotIn("decisionBoundary", analyze(src, data))
        edge = analyze(src, data, reveal=True)["decisionBoundary"]
        self.assertEqual(edge["gapFen"], 2)
        self.assertEqual(edge["candidateTieFen"], [8000, 1])
        self.assertEqual(edge["tie"]["outcome"]["candidateRank"], "tie")
        self.assertEqual(search(data, 8000)["status"], "no_strict_pair")

    def test_fractional(self):
        data = example("orders")
        data["before"][-1][-1] += 1
        edge = search(data)
        self.assertEqual(edge["gapFen"], 1)
        self.assertIsNone(edge["tie"])
        a, b = (edge[k]["outcome"] for k in ("lower", "upper"))
        self.assertEqual(a["targetRank"], b["targetRank"])
        self.assertNotEqual(a["candidateRank"], b["candidateRank"])

    def test_max(self):
        src = 'df.groupby(["channel","buyerId"]).amountFen.max().groupby(level=0).mean()'
        result = analyze(src, example("orders"), reveal=True, repair=True)
        edge = result["decisionBoundary"]
        self.assertEqual(edge["lower"]["row"][1:], ["A", "002", 8999])
        self.assertTrue(edge["lower"]["outcome"]["rankingReversed"])
        self.assertFalse(edge["upper"]["outcome"]["rankingReversed"])
        v = result["repair"]["verification"]
        if v["status"] != "unverified":
            self.assertTrue(all(v["checks"][f"boundary_{k}"] for k in ("lower","tie","upper")))
