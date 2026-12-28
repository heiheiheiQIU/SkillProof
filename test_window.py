import copy
import itertools
import unittest

from window_search import from_code, search


def differs(rows, k):
    passed = {s for s, v in rows if v >= 60}
    recent = set()
    for s in passed:
        if max([v for t, v in rows if t == s][-k:]) >= 60:
            recent.add(s)
    return passed != recent


def brute(rows, k):
    pool = list(itertools.product(sorted({s for s, _ in rows}), [59, 60]))
    for size in range(k + 2):
        for suffix in itertools.product(pool, repeat=size):
            if differs(rows + list(suffix), k):
                return size
    raise AssertionError("no witness")


class WindowTests(unittest.TestCase):
    def test_exhaustive(self):
        for size in range(1, 5):
            for history in itertools.product(("A", "B"), repeat=size):
                for scores in itertools.product((59, 60), repeat=size):
                    rows = [list(r) for r in zip(history, scores)]
                    for k in (1, 2, 3):
                        result = search(rows, k)
                        self.assertEqual(result["minimumRows"], brute(rows, k))
                        self.assertTrue(differs(rows + result["edits"], k))
                        self.assertEqual([r["different"] for r in result["prefixes"]],
                                         [False] * result["minimumRows"] + [True])

    def test_limits(self):
        rows = [["A", 0]] * 200
        old = copy.deepcopy(rows)
        r = search(rows, 8)
        self.assertEqual(r["edits"], [["A", 60]] + [["A", 59]] * 8)
        self.assertEqual(rows, old)
        for bad in [True, 0, 9, "2"]:
            with self.assertRaises(ValueError):
                search(rows, bad)
        for bad in [[], rows + [["A", 10]], [["x", 101]]]:
            with self.assertRaises(ValueError):
                search(bad)

    def test_code(self):
        src = 'df.groupby("studentId").tail(3).groupby("studentId")["score"].max().ge(60).mean()'
        rows = [["a", 60]]
        self.assertEqual(from_code(src, rows), search(rows, 3))
        for wrong in ("head(3)", "tail(9)", "tail(True)", "tail(f())"):
            self.assertEqual(from_code(src.replace("tail(3)", wrong), rows)["status"], "unsupported")

    def test_prior(self):
        rows = [["B", 60], ["A", 75], ["B", 50]]
        self.assertEqual(search(rows)["edits"], [["B", 59]])
        self.assertEqual(search(rows, 1)["status"], "already_different")

    def test_pandas(self):
        try:
            import pandas as pd
        except ImportError:
            self.skipTest("optional pandas reference")
        for rows in ([["a", 100], ["b", 10]], [["a", 30], ["b", 0]]):
            for k in range(1, 9):
                result = search(rows, k)
                for i, prefix in enumerate(result["prefixes"]):
                    df = pd.DataFrame(rows + result["edits"][:i], columns=["student", "score"])
                    recent = df.groupby("student").tail(k)
                    for label, table in (("candidate", recent), ("target", df)):
                        actual = table.groupby("student")["score"].max().ge(60).mean()
                        n, d = prefix[label]
                        self.assertAlmostEqual(actual, n/d)
