"""Matched ablations. Independent rate oracle, same four-row budget."""
from collections import Counter
from budget import Budget
from experiments.budget_eval import sample_tables, oracle
from experiments.limits import ceiling
from hypotheses import OPS, build, generate
from structural import Structural, BASIC, KINDS, apply


def replay(p, rows, specs, stats, modes):
    policy = Budget(p, 4, unique_first=True)
    stats["limit"] += ceiling(p, p.base)
    if "median_probe" in modes or modes == BASIC:
        from diagnosis import split
        for budget in (5, 6, 7, 8):
            stats[f"budget{budget}"] += sum(-policy.solve(g, budget)[1] for g in split(p.all, p.base))
    for i, spec in enumerate(specs):
        answers = []
        initial = oracle(rows, *spec)
        spent = 0
        while True:
            step = policy.next_test(initial, answers)
            assert p.labels[i] in step["remaining"] and spent + step["rowsLeft"] == 4
            if step["status"] != "query":
                stats["unique"] += step["status"] == "identified"
                stats["rows"] += spent
                break
            edits = step["edits"]
            spent += len(edits)
            assert spent <= 4
            stats[edits[0]["op"]] += 1
            answers.append(oracle(apply(rows, edits), *spec))


def run():
    variants = [(), ("new",), ("new","swap"), ("new","prepend"), ("new","new_pair"), BASIC, KINDS]
    stats = {k: Counter() for k in variants}
    for rows in sample_tables():
        for t in (60,70,90):
            for seed in OPS:
                src = f'df.groupby("studentId")["score"].{seed}().ge({t}).mean()'
                base = build(src, rows, "inverse")
                specs = generate(src)
                for k in variants:
                    replay(Structural(base, rows, specs, k), rows, specs, stats[k], k)
    for k, values in stats.items():
        print(k, dict(values))


if __name__ == "__main__":
    run()
