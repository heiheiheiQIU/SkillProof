import unittest
from demo import example
from coverage_audit import audit, cover, observed


class AuditTests(unittest.TestCase):
    def test_repeat_buyer(self):
        data = example("orders")
        rows = data["before"]
        r = audit(data, [rows[::-1]])
        self.assertEqual(r["previous"], [])
        self.assertEqual(r["new"], ["firstOrder", "lastOrder", "perOrder"])
        self.assertEqual(r["suggestedTests"], [])
        data["edit"]["row"][2] = "005"
        r = audit(data)
        self.assertEqual(r["new"], [])
        self.assertEqual(len(r["suggestedTests"]), 1)
        self.assertEqual(observed(rows+r["suggestedTests"], "SP-01"), set(r["remaining"]))

    def test_retake_and_prior(self):
        d = example("exams")
        r = audit(d)
        self.assertEqual(r["new"], ["firstAttempt", "perAttempt"])
        self.assertEqual(r["remaining"], ["lastAttempt"])
        self.assertEqual(len(r["suggestedTests"]), 1)
        s = audit(d, [d["before"] + r["suggestedTests"]])
        self.assertEqual(s["previous"], ["lastAttempt", "perAttempt"])
        self.assertEqual(s["new"], ["firstAttempt"])
        self.assertFalse(s["remaining"])

    def test_two_independent_tests(self):
        d = example("exams")
        d["edit"]["row"] = ["D", 60]
        r = audit(d)
        self.assertEqual(len(r["suggestedTests"]), 2)
        self.assertEqual(r["outsidePool"], [])
        hits = [observed(d["before"]+[row], "SP-02") for row in r["suggestedTests"]]
        self.assertEqual(set.union(*hits), set(r["remaining"]))
        self.assertTrue(all(h != set(r["remaining"]) for h in hits))

    def test_missing_witness(self):
        self.assertEqual(cover("SP-02", [["A", 60]], {"firstAttempt"}),
                         ([], ["firstAttempt"]))

    def test_bad_inputs(self):
        d = example("orders")
        with self.assertRaises(ValueError):
            audit(d, [[]])
        self.assertEqual(audit({**d, "target": "mean_per_order"})["status"], "unsupported")
        self.assertEqual(audit(None)["status"], "invalid")
