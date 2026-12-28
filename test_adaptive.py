import unittest
from itertools import product
from adaptive import search
from demo import example
from experiments.adaptive_eval import hit, run
from pandas_static import analyze
from stat_rules import MEAN_SCORE, LAST_SCORE


class AdaptiveTests(unittest.TestCase):
    def test_exhaustive(self):
        for key in (MEAN_SCORE, LAST_SCORE):
            run(key)

    def test_control(self):
        for key in (MEAN_SCORE, LAST_SCORE):
            for scores in product((0, 59, 60, 90, 100), repeat=3):
                result = search(key, [["x", s] for s in scores])
                self.assertTrue(result["outcome"]["different"])
                self.assertEqual(not result["minimumRows"], hit(key, scores))
                if result["control"]:
                    control = result["control"]
                    self.assertFalse(control["outcome"]["different"])
                    self.assertEqual(control["outcome"]["target"], result["outcome"]["target"])
                    self.assertEqual(control["edits"][-1][1], result["edits"][-1][1]+1)

    def test_multiple_students(self):
        rows = [["A", 100], ["B", 62], ["A", 100], ["C", 61]]
        self.assertEqual(search(MEAN_SCORE, rows)["edits"], [["C", 58]])
        self.assertEqual(search(LAST_SCORE, [["A", 0]])["edits"], [["A", 60], ["A", 59]])
        self.assertEqual(search(MEAN_SCORE, [["x", 100]]*200)["minimumRows"], 134)

    def test_integration(self):
        data = example("exams")
        data["before"] = [["A", 100], ["A", 100]]
        src = 'df.groupby("studentId").score.mean().ge(60).mean()'
        self.assertNotIn("adaptive", analyze(src, data))
        result = analyze(src, data, reveal=True, repair=True)
        self.assertIsNone(result["evaluation"]["suggestedRow"])
        self.assertEqual(result["adaptive"]["edits"], [["A", 19], ["A", 20]])
        v = result["repair"]["verification"]
        if v["status"] != "unverified":
            self.assertTrue(v["checks"]["adaptive"] and v["checks"]["control"])
