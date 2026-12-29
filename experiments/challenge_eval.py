"""Replay frozen assessment 02. Selection receives observations only."""
import csv
import io
import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from budget import Budget
from challenge import diagnose
from experiments.budget_eval import oracle
from hypotheses import build, generate
from structural import Structural, apply

ROOT = Path(__file__).parent
UNKNOWN = ("first_two_max","weighted","two_thirds","last_three_min")


def observe(rows, op, t):
    if op not in UNKNOWN:
        return oracle(rows, op, t)
    groups = defaultdict(list)
    for s, x in rows:
        groups[s].append(x)
    def passed(v):
        if op == "first_two_max":
            return max(v[:2]) >= t
        if op == "weighted":
            return sum(v)+v[-1] >= (len(v)+1)*t
        if op == "two_thirds":
            return 3*sum(x>=t for x in v) >= 2*len(v)
        return min(v[-3:]) >= t
    return Fraction(sum(map(passed, groups.values())), len(groups))


def trial(next_step, rows, spec, mode):
    initial = observe(rows, *spec)
    answers, trace = (), []
    spent = 0
    while True:
        step = next_step(initial, answers, mode)
        assert step["rowsLeft"] == 4-spent
        if step["status"] != "query":
            return step["status"], spent, str(initial), json.dumps(trace, default=str, separators=(",",":"))
        spent += len(step["edits"])
        assert spent <= 4
        value = observe(apply(rows, step["edits"]), *spec)
        trace.append([step.get("method","diagnosis"),step["edits"],step.get("expected"),value])
        answers += (value,)


def evaluate():
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow("table seed domain hidden mode status spent initial trace".split())
    cases = (ROOT/"challenge_cases.jsonl").read_text().splitlines()
    for idx, case in enumerate(map(json.loads, cases)):
        rows, t = case["rows"], case["t"]
        for seed in ("max","min","mean","median","last","first"):
            src = f'df.groupby("studentId")["score"].{seed}().ge({t}).mean()'
            specs = generate(src)
            p = Structural(build(src, rows, "inverse"), rows, specs)
            policy = Budget(p, 4, unique_first=True)

            @lru_cache(None)
            def next_step(initial, answers, mode):
                if mode == "base":
                    return policy.next_test(initial, answers)
                return diagnose(policy, rows, initial, answers, active=mode=="active")

            for i, spec in enumerate(specs+[(op,t) for op in UNKNOWN]):
                for mode in ("base","fixed","active"):
                    result = trial(next_step, rows, spec, mode)
                    writer.writerow([idx,seed,"in" if i<8 else "out",p.labels[i] if i<8 else spec[0],
                                     mode,*result])
    return buf.getvalue()


def summary(text):
    totals = defaultdict(Counter)
    for r in csv.DictReader(io.StringIO(text)):
        for group in (["in"] if r["domain"]=="in" else ["out",r["hidden"]]):
            counts = totals[group,r["mode"]]
            counts[r["status"]] += 1
            counts["rows"] += int(r["spent"])
    for key, counts in totals.items():
        print(*key, dict(counts))


if __name__ == "__main__":
    text = evaluate()
    dest = ROOT/"challenge_02.csv"
    if "--check" in sys.argv:
        if dest.read_text("utf8") != text:
            raise SystemExit("results changed")
    else:
        with dest.open("x", encoding="utf8", newline="") as f:
            f.write(text)
    summary(text)
