"""Exact finite-pool diagnostic policies for a black-box pass rate."""
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from itertools import product

from skillproof import ATTEMPT, STUDENT, metrics, validate, TASKS
from stat_rules import MEAN_SCORE, LAST_SCORE, RULES, compute

LABELS = (STUDENT, ATTEMPT, "first", LAST_SCORE, MEAN_SCORE, "tail2", "tail3")


def rates(rows):
    values, _ = metrics(rows, "SP-02")
    scores = defaultdict(list)
    for student, score in rows:
        scores[student].append(score)

    def ratio(fn):
        return Fraction(sum(fn(v) >= 60 for v in scores.values()), len(scores))

    return (values[STUDENT], values[ATTEMPT], ratio(lambda v: v[0]),
            compute(RULES[LAST_SCORE], rows), compute(RULES[MEAN_SCORE], rows),
            ratio(lambda v: max(v[-2:])), ratio(lambda v: max(v[-3:])))


def split(group, signature):
    buckets = defaultdict(list)
    for i in group:
        buckets[signature[i]].append(i)
    return tuple(tuple(v) for v in buckets.values())


class Planner:
    """One original table. Each query starts afresh, never accumulates prior edits."""
    def __init__(self, rows, depth=3, *, labels=LABELS, predict=rates, pool=(0, 59, 60, 100), generate_scores=None, new_scores=()):
        if type(depth) is not int or not 1 <= depth <= 3:
            raise ValueError("depth must be 1..3")
        status = validate(dict(taskId="SP-02", schemaVersion=1, columns=TASKS["SP-02"][0],
                               before=rows, target=STUDENT, candidate=ATTEMPT,
                               edit={"op": "append", "row": ["probe", 60]}))
        if status:
            raise ValueError(status)
        self.labels = tuple(labels)
        self.predict = predict
        self.base = predict(rows)
        self.all = tuple(range(len(self.labels)))
        self.tests = {}
        if new_scores:
            used = {s for s, _ in rows}
            fresh = next(f"new{i}" for i in range(len(rows)+1) if f"new{i}" not in used)
            for score in new_scores:
                edits = [[fresh, score]]
                sig = predict(rows + edits)
                partition = split(self.all, sig)
                if len(partition) > 1:
                    self.tests.setdefault(partition, (edits, sig))
        for size in range(1, depth+1):
            for student in sorted({r[0] for r in rows}):
                candidates = generate_scores(student, size) if generate_scores else product(pool, repeat=size)
                for scores in candidates:
                    edits = [[student, v] for v in scores]
                    sig = predict(rows + edits)
                    partition = split(self.all, sig)
                    if len(partition) > 1:
                        self.tests.setdefault(partition, (edits, sig))
        self.pool = list(self.tests.values())
        profiles = list(zip(*(sig for _, sig in self.pool))) if self.pool else [()] * len(self.labels)

        def active(group):
            return len({profiles[i] for i in group}) > 1

        @lru_cache(None)
        def solve(groups, fixed):
            # Total row cost over equally weighted hypotheses. Fixed uses one
            # next query for all unresolved groups; adaptive optimizes each branch.
            if not groups:
                return 0, None
            best = None
            weight = sum(map(len, groups))
            for j, (edits, sig) in enumerate(self.pool):
                parts = tuple(p for g in groups for p in split(g, sig))
                if len(parts) == len(groups):
                    continue
                pending = tuple(sorted(p for p in parts if active(p)))
                future = (solve(pending, True)[0] if fixed else
                          sum(solve((p,), False)[0] for p in pending))
                choice = (weight * len(edits) + future, j)
                if best is None or choice < best:
                    best = choice
            return best

        self._active = active
        self._solve = solve

    def costs(self, observed):
        group = tuple(i for i in self.all if self.base[i] == observed)
        if not group:
            raise ValueError("unmodeled output")
        groups = (group,) if self._active(group) else ()
        return tuple(Fraction(self._solve(groups, mode)[0], len(group)) for mode in (False, True))

    def next_test(self, observed, answers=()):
        group = tuple(i for i in self.all if self.base[i] == observed)
        for answer in (*answers, None):
            names = [self.labels[i] for i in group]
            if not group:
                return dict(status="unmodeled", remaining=[])
            if not self._active(group):
                return dict(status="identified" if len(group)==1 else "indistinguishable",
                            remaining=names)
            cost, j = self._solve((group,), False)
            edits, sig = self.pool[j]
            if answer is None:
                return dict(status="query", remaining=names, edits=edits,
                            expectedRows=str(Fraction(cost, len(group))),
                            branches={str(sig[p[0]]): [self.labels[i] for i in p]
                                      for p in split(group, sig)})
            group = tuple(i for i in group if sig[i] == answer)


if __name__ == "__main__":
    import argparse
    import json
    from demo import example
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("answers", nargs="*", type=Fraction)
    args = parser.parse_args()
    planner = Planner(example("exams")["before"])
    print(json.dumps(planner.next_test(Fraction(2, 3), args.answers), indent=2))
