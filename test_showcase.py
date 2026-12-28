import unittest
from demo import example
from showcase import inspect_case, scenes, SCENES
from showcase_report import report


class ShowcaseTests(unittest.TestCase):
    def test_report(self):
        items = list(scenes())
        page = report(items)
        self.assertEqual(page.count("<article "), 3)
        self.assertIn("<mark>amount.count()</mark>", page)
        self.assertIn("A 73.33 / B 95.00", page)
        self.assertIn("A 110.00 / B 95.00", page)
        self.assertIn("最少追加 2 行", page)
        self.assertNotIn("<script", page)
        for name, _, _, result in items:
            v = result["repair"]["verification"]
            if v.get("reason") == "pandas_unavailable":
                self.assertIn("未完成独立复验", page)
            else:
                self.assertEqual(v["status"], "passed")
                if name == "window":
                    self.assertTrue(v["checks"]["prefix2"])
        self.assertIn("lastAttempt", items[1][3]["audit"]["remaining"])

    def test_rejection(self):
        src = SCENES["window"][1]
        self.assertEqual(inspect_case(src, example("orders"))["status"], "unsupported")
        data = example("exams")
        self.assertEqual(inspect_case(src.replace("tail", "head"), data)["status"], "unsupported")
        data["before"] = []
        self.assertEqual(inspect_case(src, data)["status"], "insufficient")
