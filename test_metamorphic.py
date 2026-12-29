from fractions import Fraction
from itertools import product
import unittest

from metamorphic import probe
from structural import apply


class RelationTests(unittest.TestCase):
    def test_short_histories(self):
        for n in range(1, 5):
            for v in product((0,59,60,100), repeat=n):
                rows = [["A", x] for x in v]
                for fn in (min, max):
                    expected = Fraction(int(fn(v) >= 60))
                    for allow in (False, True):
                        item = probe(rows, fn.__name__+">=60", [(rows,expected)], 2, allow)
                        if not item:
                            continue
                        self.assertLessEqual(len(item["edits"]), 2)
                        new = [x for _,x in apply(rows, item["edits"])]
                        self.assertEqual(fn(new), fn(v))
                        lo, hi = item["windows"]
                        for k in range(lo,hi+1):
                            self.assertNotEqual(fn(v[-k:])>=60, fn(new[-k:])>=60)
                        self.assertEqual(v, tuple(x for _,x in rows))

    def test_replacement(self):
        rows = [["A",0],["A",80],["A",30],["A",90]]
        step = probe(rows, "min>=60", [(rows,0)], 1, True)
        self.assertEqual(step["windows"], [2,3])
        self.assertEqual(apply(rows,step["edits"])[2], ["A",100])
        self.assertIsNone(probe(rows,"min>=60",[(rows,0)],0))
        self.assertIsNone(probe(rows,"mean>=60",[(rows,0)],3))
