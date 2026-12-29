"""Window stress test and retrospective replay on assessment 02."""
import json
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from budget import Budget
from challenge import diagnose
from experiments.challenge_eval import ROOT, UNKNOWN, observe
from hypotheses import generate, build
from structural import Structural, apply


def oracle(rows, op, t):
    if ":" not in op:
        return observe(rows, op, t)
    kind, k = op.split(":")
    histories = defaultdict(list)
    for s, x in rows:
        histories[s].append(x)
    fn = max if kind == "max" else min
    return Fraction(sum(fn(v[-int(k):]) >= t for v in histories.values()), len(histories))


def run(frozen=True):
    path = ROOT/("mr_cases.jsonl" if frozen else "challenge_cases.jsonl")
    outside = [f"{op}:{k}" for op in ("min","max") for k in (2,3,4)] if frozen else UNKNOWN
    stats = defaultdict(Counter)
    for case in map(json.loads, path.read_text().splitlines()):
        rows, t = case["rows"], case["t"]
        for seed in ("max","min","mean","median","last","first"):
            src = f'df.groupby("studentId")["score"].{seed}().ge({t}).mean()'
            specs = generate(src)
            planner = Structural(build(src, rows, "inverse"), rows, specs)
            policy = Budget(planner, 4, unique_first=True)
            @lru_cache(None)
            def choose(initial, answers, mode):
                return diagnose(policy, rows, initial, answers, relation=mode)
            for i, spec in enumerate(specs + [(op,t) for op in outside]):
                initial = oracle(rows, *spec)
                for mode in (None,"append","replace"):
                    answers = ()
                    spent = 0
                    while True:
                        step = choose(initial, answers, mode)
                        assert step["rowsLeft"] == 4-spent
                        if step["status"] != "query":
                            break
                        edits = step["edits"]
                        spent += len(edits)
                        assert spent <= 4
                        answers += (oracle(apply(rows, edits), *spec),)
                    keys = ["in"] if i < 8 else ["out",spec[0]]
                    for group in keys:
                        counts = stats[group, mode]
                        counts[step["status"]] += 1
                        counts["rows"] += spent
    for key, c in stats.items():
        print(*key, c["unmodeled"]+c["contradicted"], c["budget_limited"],
              c["consistent"], c["unchecked"], c["rows"])


if __name__ == "__main__":
    print("rule mode detected limited consistent unchecked rows")
    run()
    run(False)
