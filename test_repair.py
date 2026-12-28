import importlib.util
import unittest
from unittest.mock import patch

from demo import example
from pandas_static import analyze, PATTERNS
from skillproof import ORDER, ATTEMPT
from test_flow import PER_ORDER, RAW

HAS_PANDAS = importlib.util.find_spec("pandas") is not None


class RepairTests(unittest.TestCase):
    def test_opt_in(self):
        data = example("orders")
        self.assertNotIn("repair", analyze(PER_ORDER, data, repair=True))
        self.assertNotIn("repair", analyze(PER_ORDER, data, reveal=True))
        data["target"] = ORDER
        self.assertNotIn("repair", analyze(PER_ORDER, data, reveal=True, repair=True))
        src = 'df.groupby("channel")["amountFen"].sum()/df.groupby("channel")["buyerId"].nunique()'
        self.assertEqual(analyze(src, data, reveal=True, repair=True)["repair"]["status"],
                         "unsupported_target")

    def test_missing_dependency(self):
        with patch.dict("sys.modules", {"pandas": None}):
            r = analyze(RAW, example("exams"), reveal=True, repair=True)
            self.assertEqual(r["repair"]["verification"]["status"], "unverified")

    @unittest.skipUnless(HAS_PANDAS, "optional pandas reference")
    def test_forward(self):
        for task, rule, extra in [("SP-01", ORDER, PER_ORDER), ("SP-02", ATTEMPT, RAW)]:
            data = example("orders" if task == "SP-01" else "exams")
            for src in PATTERNS[task, rule] + [extra]:
                with self.subTest(src=src):
                    r = analyze(src, data, reveal=True, repair=True)
                    v = r["repair"]["verification"]
                    self.assertEqual(v["status"], "passed")
                    expected = {"original", "edit", "suggested", "regression1", "regression2"}
                    if task == "SP-01":
                        expected.update(("boundary_lower", "boundary_tie", "boundary_upper"))
                    self.assertEqual(set(v["checks"]), expected)

    @unittest.skipUnless(HAS_PANDAS, "optional pandas reference")
    def test_independent_failure(self):
        with patch("pandas_repair._compute", return_value=0.0):
            r = analyze('df["score"].ge(60).mean()', example("exams"), reveal=True, repair=True)
            self.assertEqual(r["repair"]["verification"]["status"], "failed")

    def test_manual_review(self):
        src = '(df["score"] # retain\n .ge(60).mean())'
        r = analyze(src, example("exams"), reveal=True, repair=True)
        self.assertEqual(r["repair"]["status"], "manual_review")
