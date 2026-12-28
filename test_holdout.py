import unittest
from exam_contrast import contrast, supplement
from experiments.holdout import fresh, select, RULES
from coverage_audit import additions, observed


class HoldoutTests(unittest.TestCase):
    def test_reverse(self):
        rows = [["x", 90], ["y", 50]]
        pool = list(additions("SP-02", rows))
        chosen = [["x", 0]]
        self.assertEqual(supplement(rows, pool, chosen), [["x", 0], ["y", 100]])
        self.assertEqual(chosen, [["x", 0]])
        with self.assertRaises(ValueError):
            contrast(rows + rows, pool)

    def test_preserves_witnesses(self):
        for task, _, _, _, rows in fresh():
            pool = list(additions(task, rows))
            for rule in RULES:
                methods = select(rows, pool, set(RULES[:3]) - {rule})
                old, new = methods["cover"], methods["hybrid"]
                self.assertEqual(new[:len(old)], old)
                self.assertLessEqual(len(new), 2)
                if rule != "meanScore":
                    possible = (rule == "perAttempt" or
                                any((v < 60) == (rule == "firstAttempt") for _, v in rows))
                    self.assertEqual(any(rule in observed(rows + [r], task) for r in new),
                                     possible)
