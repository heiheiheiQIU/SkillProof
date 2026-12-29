"""Frozen 01 replay. Run python -m experiments.generalization [--check]."""
import csv
import io
import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

from budget import Budget
from experiments.budget_eval import oracle
from experiments.holdout_cases import render
from hypotheses import build, generate
from structural import Structural, KINDS, apply

ROOT = Path(__file__).parent
OUT = ("attempt", "tailmax", "tailmean", "majority")


def observe(rows, op, t):
    if op not in OUT:
        return oracle(rows, op, t)
    if op == "attempt":
        return Fraction(sum(x >= t for _, x in rows), len(rows))
    groups = defaultdict(list)
    for s, x in rows:
        groups[s].append(x)

    def passed(v):
        recent = v[-2:]
        if op == "tailmax":
            return max(recent) >= t
        if op == "tailmean":
            return sum(recent) >= t * len(recent)
        return 2 * sum(x >= t for x in v) > len(v)
    return Fraction(sum(map(passed, groups.values())), len(groups))


def trial(policy, rows, spec, truth):
    initial = observe(rows, *spec)
    answers, trace = [], []
    spent = 0
    while True:
        state = policy.next_test(initial, answers)
        assert spent + state["rowsLeft"] == 4
        if state["status"] != "query":
            break
        edits = state["edits"]
        spent += len(edits)
        assert spent <= 4
        answer = observe(apply(rows, edits), *spec)
        answers.append(answer)
        trace.append([edits, str(answer)])
    lost = int(truth is not None and truth not in state["remaining"])
    return [state["status"], spent, lost, str(initial), "|".join(state["remaining"]),
            json.dumps(trace, separators=(",", ":"))]


def evaluate():
    raw = (ROOT/"holdout_cases.jsonl").read_text(encoding="utf8")
    assert raw == render()
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow("id distribution seed strategy domain hidden status spent lost initial remaining trace".split())
    for item in map(json.loads, raw.splitlines()):
        rows, t = item["rows"], item["threshold"]
        for seed in ("max","min","mean","median","last","first"):
            src = f'df.groupby("studentId")["score"].{seed}().ge({t}).mean()'
            base = build(src, rows, "inverse")
            specs = generate(src)
            for name, modes in [("append", ()), ("new", ("new",)), ("full", KINDS)]:
                p = Structural(base, rows, specs, modes)
                policy = Budget(p, 4, unique_first=True)
                for i, spec in enumerate(specs + [(op, t) for op in OUT]):
                    truth = p.labels[i] if i < len(specs) else None
                    writer.writerow([item["id"], item["kind"], seed, name,
                                     "in" if truth else "out", truth or spec[0],
                                     *trial(policy, rows, spec, truth)])
    return buf.getvalue()


def summary(text):
    stats = defaultdict(Counter)
    for r in csv.DictReader(io.StringIO(text)):
        groups = [r["strategy"]]
        if r["strategy"] == "full":
            groups.append(r["distribution"])
            if r["domain"] == "out":
                groups.append(r["hidden"])
        for key in groups:
            counts = stats[r["domain"], key]
            counts[r["status"]] += 1
            counts["rows"] += int(r["spent"])
            counts["lost"] += int(r["lost"])
    for key, counts in stats.items():
        print(*key, dict(counts))


if __name__ == "__main__":
    result = evaluate()
    path = ROOT/"generalization_01.csv"
    if "--check" in sys.argv:
        if path.read_text("utf8") != result:
            raise SystemExit("results differ")
    else:
        with path.open("x", encoding="utf8", newline="") as f:
            f.write(result)
    summary(result)
