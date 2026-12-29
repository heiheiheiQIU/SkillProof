"""Hard row budget, uniform prior, independent probes on the original table."""
from functools import lru_cache
from fractions import Fraction
from diagnosis import split


class Budget:
    def __init__(self, planner, rows=3, *, greedy=False, unique_first=False):
        if type(rows) is not int or rows < 0:
            raise ValueError("nonnegative integer row budget required")
        self.rows = rows
        self.planner = planner

        @lru_cache(None)
        def solve(group, left):
            n = len(group)
            # Total survivors, negative singleton count, total rows, test index.
            best = (n*n, -int(n == 1), 0, None)
            if left == 0 or n < 2:
                return best
            choices = []
            for j, (edits, sig) in enumerate(planner.pool):
                cost = len(edits)
                if cost > left:
                    continue
                parts = split(group, sig)
                if len(parts) > 1:
                    gain = n*n - sum(len(p)**2 for p in parts)
                    choices.append((-Fraction(gain, cost), cost, j, parts))
            if greedy and choices:
                choices = [min(choices)]
            for _, cost, j, parts in choices:
                children = [solve(p, left-cost) for p in parts]
                value = (sum(c[0] for c in children), sum(c[1] for c in children),
                         n*cost + sum(c[2] for c in children), j)
                if unique_first:
                    best = min(best, value, key=lambda v: (v[1], v[0], v[2], v[3]))
                else:
                    best = min(best, value)
            return best
        self.solve = solve

    def next_test(self, observed, answers=()):
        p = self.planner
        group = tuple(i for i in p.all if p.base[i] == observed)
        left = self.rows
        for step in range(len(answers)+1):
            state = dict(remaining=[p.labels[i] for i in group], rowsLeft=left)
            if not group:
                return dict(state, status="unmodeled")
            survivors, negative, cost, j = self.solve(group, left)
            if j is None:
                if step < len(answers):
                    raise ValueError("answer after last test")
                status = "identified" if len(group)==1 else (
                    "budget_limited" if p._active(group) else "indistinguishable")
                return dict(state, status=status)
            edits, sig = p.pool[j]
            if step == len(answers):
                return dict(state, status="query", edits=edits,
                            expectedRemaining=str(Fraction(survivors, len(group))),
                            uniqueChance=str(Fraction(-negative, len(group))),
                            expectedRows=str(Fraction(cost, len(group))),
                            branches={str(sig[g[0]]): [p.labels[i] for i in g]
                                      for g in split(group, sig)})
            left -= len(edits)
            group = tuple(i for i in group if sig[i] == answers[step])
