"""From repository root: python -m experiments.baseline [--check]."""
import csv
import io
import random
import sys
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from coverage_audit import additions, cover, observed, outputs

SEED = 20270115
ROOT = Path(__file__).parent


def tables():
    rng = random.Random(SEED)
    for n in (4, 8, 16):
        for i in range(20):
            ids = [f"u{k:02}" for k in range(n)]
            rng.shuffle(ids)
            orders = [[f"o{k}", "AB"[k % 2], uid, rng.randint(1, 20000)]
                      for k, uid in enumerate(ids)]
            yield "SP-01", "orders", n, i, orders
            for label, passed in (("none", 0), ("one", 1), ("half", n//2),
                                  ("except_one", n-1), ("all", n)):
                rng.shuffle(ids)
                scores = [[uid, rng.randint(60, 100) if k < passed else rng.randint(0, 59)]
                          for k, uid in enumerate(ids)]
                yield "SP-02", label, n, i, scores


def boundary(task, rows, pool):
    if task == "SP-01":
        # Smallest and largest amounts in the shared pool, across channels.
        return [next(r for r in pool if r[1] == c and r[-1] == x)
                for c, x in (("A", 1), ("B", 10000))]
    failed = sorted(s for s, v in rows if v < 60)
    passed = sorted(s for s, v in rows if v >= 60)
    return [[(failed or passed)[0], 60], [(passed or failed)[0], 59]]


def extremes(task, rows, pool):
    if task == "SP-01":
        return boundary(task, rows, pool)
    # Opposite extreme first, including when everyone passed or failed.
    failed = sorted(s for s, v in rows if v < 60)
    passed = sorted(s for s, v in rows if v >= 60)
    if failed:
        return [[failed[0], 100], [(passed or failed)[0], 0]]
    return [[passed[0], 0], [passed[0], 100]]


def held_out(task, rows, row):
    """Unseen alternative: max order per buyer, or pass by mean score.
    Exactly one original row per entity. Only the edited entity can change.
    """
    if task == "SP-01":
        return min(row[-1], next(r[-1] for r in rows if r[1:3] == row[1:3])) > 0
    a = dict(rows)[row[0]]
    b = row[1]
    return (max(a, b) >= 60) != (a+b >= 120)


def experiment(task, rows):
    target, variants = outputs(rows, task)
    assert all(v == target for v in variants.values())
    pool = list(additions(task, rows))
    assert len(set(map(tuple, pool))) == 4*len(rows)
    hits = [observed(rows+[r], task) for r in pool]
    for r, hit in zip(pool, hits):
        if task == "SP-01":
            expected_hits = set(variants)  # positive repeat, multiple buyers per channel
        else:
            was_pass = dict(rows)[r[0]] >= 60
            now_pass = r[1] >= 60
            expected_hits = set()
            if was_pass != now_pass:
                expected_hits.add("lastAttempt" if was_pass else "firstAttempt")
            passed = sum(v >= 60 for _, v in rows)
            n = len(rows)
            if (passed + int(now_pass)) * n != (passed + int(now_pass and not was_pass)) * (n+1):
                expected_hits.add("perAttempt")
        assert hit == expected_hits
    hidden = [held_out(task, rows, r) for r in pool]
    reachable = set.union(*hits)
    chosen, outside = cover(task, rows, set(variants), exhaustive=True)
    assert set(outside) == set(variants)-reachable
    assert 1 <= len(chosen) <= 2
    fixed = boundary(task, rows, pool)
    assert len(fixed) == len(set(map(tuple, fixed))) == 2

    def score(indices):
        detected = set().union(*(hits[i] for i in indices))
        return (len(detected), int(detected == reachable), int(any(hidden[i] for i in indices)))

    for budget in (1, 2):
        random_scores = [score(pair) for pair in combinations(range(len(pool)), budget)]
        if budget < len(chosen):
            assert not any(s[1] for s in random_scores)
        if budget == 2:
            assert score([pool.index(r) for r in chosen])[1]
        means = [Fraction(sum(col), len(random_scores)) for col in zip(*random_scores)]
        for name, selected, cost in (("random", None, budget), ("boundary", fixed, budget),
                                     ("extremes", extremes(task, rows, pool), budget),
                                     ("cover", chosen, len(pool))):
            picks = selected[:budget] if selected else []
            values = score([pool.index(r) for r in picks]) if selected else means
            yield (name, budget, len(picks) if selected else budget, cost, len(reachable),
                   *(float(v) for v in (Fraction(values[0], 3), *values[1:])))


def render():
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow("task stratum n replicate method budget shown probes reachable coverage full hidden".split())
    stats = {}
    for task, label, n, i, rows in tables():
        for row in experiment(task, rows):
            writer.writerow((task, label, n, i, *row))
            name, budget, shown, probes, reachable, *scores = row
            for group in (task, label):
                stats.setdefault((group, budget, name), []).append([shown, probes, reachable, *scores])
    summary = ["group,budget,method,tables,shown,probes,reachable,coverage,full,hidden"]
    for (group, budget, name), items in stats.items():
        means = [sum(col)/len(items) for col in zip(*items)]
        summary.append(f"{group},{budget},{name},{len(items)}," +
                       ",".join(f"{x:.6f}" for x in means))
    return {"trials.csv": buf.getvalue(), "summary.csv": "\n".join(summary)+"\n"}


if __name__ == "__main__":
    for name, content in render().items():
        path = ROOT/name
        if "--check" in sys.argv:
            if path.read_text(encoding="utf8") != content:
                raise SystemExit(f"Mismatch: {name}")
        else:
            path.write_text(content, encoding="utf8", newline="")
        print(name, "OK")
