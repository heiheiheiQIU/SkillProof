"""Exploratory leave-one-rule-out evaluation. No file writes."""
from collections import defaultdict
from math import comb
from random import Random
from coverage_audit import additions, cover, observed
from experiments.baseline import tables, boundary, extremes, held_out
from exam_contrast import contrast, supplement

RULES = ("firstAttempt", "lastAttempt", "perAttempt", "meanScore")


def select(rows, pool, visible):
    chosen, _ = cover("SP-02", rows, visible)
    return {"cover": chosen, "boundary": boundary("SP-02", rows, pool),
            "extremes": extremes("SP-02", rows, pool), "contrast": contrast(rows, pool),
            "hybrid": supplement(rows, pool, chosen)}


def fresh():
    rng = Random(31729)
    for n in (5, 11, 23):
        for i in range(100):
            yield "SP-02", "uniform", n, i, [[str(j), rng.randrange(101)] for j in range(n)]


def run(source=tables):
    scores = defaultdict(list)
    for task, _, _, _, rows in source():
        if task != "SP-02":
            continue
        pool = list(additions(task, rows))
        for rule in RULES:
            visible = set(RULES[:3]) - {rule}
            selections = select(rows, pool, visible)
            hits = {tuple(r) for r in pool if (
                held_out(task, rows, r) if rule == "meanScore"
                else rule in observed(rows + [r], task))}
            for k in (1, 2):
                n = len(pool)
                record = {"reachable": int(bool(hits)),
                          "random": 1 - comb(n-len(hits), k)/comb(n, k)}
                for method, picks in selections.items():
                    assert len(set(map(tuple, picks))) == len(picks) <= 2
                    assert all(r in pool for r in picks)
                    record[method] = int(any(tuple(r) in hits for r in picks[:k]))
                prefix = selections["cover"][:k]
                remaining = n - len(prefix)
                record["randomFill"] = (1 if record["cover"] else
                    1 - comb(remaining-len(hits), k-len(prefix))/comb(remaining, k-len(prefix)))
                scores[rule, k].append(record)
    print("rule budget tables reachable random cover boundary extremes contrast hybrid randomFill")
    for (rule, k), records in scores.items():
        print(rule, k, len(records), *(f"{100*sum(r[m] for r in records)/len(records):.2f}"
                                      for m in records[0]))


if __name__ == "__main__":
    run()
    run(fresh)
