"""Replay generated hypotheses with independently computed Pandas outputs."""
from fractions import Fraction
from hypotheses import build, generate, OPS


def run():
    import pandas as pd
    rows = [["A", 80], ["B", 70], ["C", 40]]
    cache = {}

    def observe(table, op, t):
        key = (tuple(map(tuple, table)), op)
        if key not in cache:
            scores = pd.DataFrame(table, columns=["studentId","score"])
            cache[key] = scores.groupby("studentId")["score"].agg(op)
        return Fraction(int(cache[key].ge(t).sum()), len(cache[key]))

    for t in (60, 70, 90):
        for strategy in ("fixed", "uniform", "expanded"):
            total = unique = cost = 0
            for seed in OPS:
                src = f'df.groupby("studentId")["score"].{seed}().ge({t}).mean()'
                planner = build(src, rows, strategy)
                for i, (op, threshold) in enumerate(generate(src)):
                    original = observe(rows, op, threshold)
                    answers = []
                    for _ in planner.labels:
                        step = planner.next_test(original, answers)
                        if step["status"] != "query":
                            break
                        answers.append(observe(rows + step["edits"], op, threshold))
                        cost += len(step["edits"])
                    assert step["status"] in ("identified", "indistinguishable")
                    assert planner.labels[i] in step["remaining"]
                    total += 1
                    unique += step["status"] == "identified"
            print(t, strategy, total, unique, cost)


if __name__ == "__main__":
    run()
