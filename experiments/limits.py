"""Exact identifiability within the inverse score planner's test family."""
from collections import Counter
from experiments.budget_eval import sample_tables, replay
from hypotheses import build, OPS, generate
from diagnosis import split
from budget import Budget


def ceiling(p, base):
    profiles = [(base[i], *(sig[i] for _, sig in p.pool)) for i in p.all]
    return sum(v == 1 for v in Counter(profiles).values())


def counts(p, base):
    groups = split(p.all, base)
    policy = Budget(p, unique_first=True)
    bound = ceiling(p, base)
    curve = [sum(-policy.solve(g, k)[1] for g in groups) for k in range(9)]
    assert curve == sorted(curve) and curve[-1] <= bound
    return curve + [bound]


def run():
    sums = {k: [0]*10 for k in ("existing", "individual", "fresh")}
    original = 0
    for rows in sample_tables():
        for t in (60, 70, 90):
            for seed in OPS:
                src = f'df.groupby("studentId")["score"].{seed}().ge({t}).mean()'
                p = build(src, rows, "inverse")
                q = build(src, rows, "inverse", allow_new=True)
                # Once original individual flags are known, a one-student
                # query's total change determines that student's new flag.
                histories = [[x for s, x in rows if s == name] for name in sorted(dict(rows))]
                flags = [tuple(OPS[op](v) >= threshold for v in histories)
                         for op, threshold in generate(src)]
                standard = Budget(p)
                original += sum(-standard.solve(g, 3)[1] for g in split(p.all, p.base))
                specs = generate(src)
                old = counts(p, p.base)
                detail = counts(p, flags)
                fresh = counts(q, q.base)
                for planner, curve in ((p, old), (q, fresh)):
                    assert replay(Budget(planner, 3, unique_first=True), rows, specs)[1] == curve[3]
                assert all(a <= b and a <= c for a, b, c in zip(old, detail, fresh))
                for key, values in zip(sums, (old, detail, fresh)):
                    sums[key] = [a+b for a,b in zip(sums[key], values)]
    print("original", original)
    for name, values in sums.items():
        print(name, *values)


if __name__ == "__main__":
    run()
