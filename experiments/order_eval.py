"""Independent integer oracle. Run python -m experiments.order_eval."""
from collections import defaultdict, Counter
from random import Random
from demo import example
from order_boundary import search
from skillproof import ORDER
from stat_rules import MAX_ORDER


def tables():
    rng = Random(20270119)
    for repeat in (False, True):
        for _ in range(100):
            rows = []
            for c in "AB":
                for i in range(rng.randint(1, 4)):
                    for j in range(1 + (rng.randrange(3) if repeat else 0)):
                        rows.append([str(len(rows)), c, str(i), rng.randint(1, 75)])
            yield rows


def sign(values):
    a, b = values["A"], values["B"]
    diff = a[0]*b[1] - b[0]*a[1]
    return (diff > 0) - (diff < 0)


def ranks(rows, key):
    groups = {"A": defaultdict(list), "B": defaultdict(list)}
    for _, c, s, x in rows:
        groups[c][s].append(x)
    target, actual = {}, {}
    for c, g in groups.items():
        total = sum(map(sum, g.values()))
        target[c] = total, len(g)
        actual[c] = ((total, sum(map(len, g.values()))) if key == ORDER else
                     (sum(map(max, g.values())), len(g)))
    return sign(actual), sign(target)


def scan(points):
    pairs = []
    for (c, buyer), samples in points.items():
        previous = {}
        for x, (a, t) in samples:
            if not a or not t:
                continue
            if (-a, t) in previous:
                lo = previous[-a, t]
                pairs.append((x-lo, lo, c, buyer))
            previous[a, t] = x
    return min(pairs, default=None)


def run(key):
    stats = Counter()
    for rows in tables():
        points = {(c, s): [] for _, c, s, _ in rows}
        for (c, s), samples in points.items():
            for x in range(1, 101):
                samples.append((x, ranks(rows + [["extra", c, s, x]], key)))
        best = scan(points)
        result = search(dict(example("orders"), before=rows, candidate=key), limit=100)
        got = None
        if result["status"] == "found":
            _, c, s, lo = result["lower"]["row"]
            got = result["gapFen"], lo, c, s
            assert result["upper"]["row"][1:] == [c, s, lo + got[0]]
            stats[f"gap{got[0]}"] += 1
        assert got == best, (got, best, rows)
        stats["tables"] += 1
        for name, pool in (("fixed", {1, 25, 50, 100}), ("ends", {1, 100})):
            found = scan({k: [r for r in v if r[0] in pool] for k, v in points.items()})
            if found:
                stats[name] += 1
                stats[name + "_optimal_gap"] += found[0] == best[0]
    return dict(stats)


if __name__ == "__main__":
    for rule in (ORDER, MAX_ORDER):
        print(rule, run(rule))
