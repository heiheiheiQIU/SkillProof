"""Paired comparison, all strategies use at most three appended rows per path."""
from collections import defaultdict
from fractions import Fraction
from random import Random
from budget import Budget
from hypotheses import OPS, build, generate


def oracle(table, op, t):
    groups = defaultdict(list)
    for student, score in table:
        groups[student].append(score)
    def passes(v):
        s = sorted(v)
        n = len(v)
        return {"min": s[0]>=t, "max": s[-1]>=t, "mean": sum(v)>=t*n,
                "median": s[n//2]+s[(n-1)//2]>=2*t,
                "first": v[0]>=t, "last": v[-1]>=t}[op]
    return Fraction(sum(passes(v) for v in groups.values()), len(groups))


def replay(policy, rows, specs):
    totals = [0, 0, 0]
    for i, spec in enumerate(specs):
        initial = oracle(rows, *spec)
        answers = []
        spent = 0
        while True:
            state = policy.next_test(initial, answers)
            assert spent + state["rowsLeft"] == policy.rows
            assert policy.planner.labels[i] in state["remaining"]
            if state["status"] != "query":
                break
            spent += len(state["edits"])
            assert spent <= policy.rows
            answers.append(oracle(rows + state["edits"], *spec))
        totals[0] += len(state["remaining"])
        totals[1] += state["status"] == "identified"
        totals[2] += spent
    return totals


def sample_tables():
    rng = Random(20270120)
    return [[[str(i), rng.randrange(101)] for i in range(n) for _ in range(m)]
              for n in (2, 4, 6) for m in (1, 2) for _ in range(2)]


def run():
    tables = sample_tables()
    for threshold in (60, 70, 90):
        stats = defaultdict(lambda: [0, 0, 0])
        for rows in tables:
            for seed in OPS:
                source = f'df.groupby("studentId")["score"].{seed}().ge({threshold}).mean()'
                specs = generate(source)
                for pool in ("fixed", "uniform", "expanded", "inverse"):
                    p = build(source, rows, pool)
                    for greedy in ([False, True] if pool == "expanded" else [False]):
                        name = "greedy" if greedy else pool
                        scores = replay(Budget(p, greedy=greedy), rows, specs)
                        if pool == "inverse":
                            assert (scores[0], -scores[1], scores[2]) <= previous
                        if pool == "expanded" and not greedy:
                            previous = (scores[0], -scores[1], scores[2])
                        if not greedy:
                            optimum = scores[0]
                        else:
                            assert optimum <= scores[0]
                        for i, v in enumerate(scores):
                            stats[name][i] += v
        for name, values in stats.items():
            print(threshold, name, len(tables)*len(OPS)*8, *values)


if __name__ == "__main__":
    run()
