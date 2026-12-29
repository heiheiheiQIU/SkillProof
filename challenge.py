"""Post-identification probes. No hidden implementation is passed to the policy."""
from collections import defaultdict
from fractions import Fraction
from itertools import product

from hypotheses import OPS
from structural import apply

MUTATIONS = ("drop_first", "drop_last", "repeat_first", "repeat_last",
             "odd", "even", "minus_two", "plus_two")


def outcomes(table, label):
    op, threshold = label.split(">=")
    t = int(threshold)
    histories = defaultdict(list)
    for s, v in table:
        histories[s].append(v)
    counts = [0]*9
    for v in histories.values():
        variants = (v, v[1:] or v, v[:-1] or v, v[:1]+v, v+v[-1:],
                    v[::2], v[1::2] or v, v, v)
        for i, seq in enumerate(variants):
            limit = t + (-2 if i==7 else 2 if i==8 else 0)
            counts[i] += OPS[op](seq) >= limit
    return tuple(Fraction(c, len(histories)) for c in counts)


def probe(rows, label, history, left, active=True):
    """History includes (original table, output), then independent queries."""
    if not left:
        return None
    seen = set()
    live = set(range(1,9))
    for table, actual in history:
        seen.add(tuple(map(tuple, table)))
        values = outcomes(table, label)
        if values[0] != actual:
            raise ValueError("candidate inconsistent with observations")
        live = {i for i in live if values[i] == actual}
    ids = sorted(dict(rows))
    t = int(label.split(">=")[1])
    best = (0, 0)
    winner = None

    def consider(edits):
        table = apply(rows, edits)
        key = tuple(map(tuple, table))
        if key in seen:
            return None
        values = outcomes(table, label)
        excluded = [MUTATIONS[i-1] for i in sorted(live) if values[i] != values[0]]
        return dict(edits=edits, expected=values[0], excluded=excluded)

    if active and live:
        scores = sorted({0, max(0,t-1), t, 100})
        for size in range(1, min(2,left)+1):
            for s, mode in product(ids, ("append","prepend")):
                for seq in product(scores, repeat=size):
                    item = consider([dict(op=mode, row=[s,x]) for x in seq])
                    if item and item["excluded"]:
                        rank = (Fraction(len(item["excluded"]), size), -size)
                        if rank > best:
                            best, winner = rank, item
    if winner:
        return dict(winner, method="active")
    for s, mode, x in product(ids, ("append","prepend"), (0,100)):
        item = consider([dict(op=mode, row=[s,x])])
        if item:
            return dict(item, method="fixed")


def diagnose(policy, rows, observed, answers=(), *, active=True, relation=None):
    """Replay exactly the queries so far. Returns at most one next test."""
    history = [(rows, observed)]
    for i in range(len(answers)+1):
        step = policy.next_test(observed, answers[:i])
        if step["status"] != "query":
            break
        if i == len(answers):
            return dict(step, phase="diagnosis")
        history.append((apply(rows, step["edits"]), answers[i]))
    if step["status"] != "identified":
        return dict(step, phase="diagnosis")
    label = step["remaining"][0]
    left = step["rowsLeft"]
    start = i
    while True:
        item = None
        if relation is not None:
            from metamorphic import probe as invariant
            if relation not in ("append", "replace"):
                raise ValueError("unknown relation")
            item = invariant(rows, label, history, left, relation == "replace")
        if item is None:
            item = probe(rows, label, history, left, active)
        if not item:
            if i < len(answers):
                raise ValueError("answer after final probe")
            return dict(status="consistent" if i>start else "unchecked", candidate=label,
                        phase="challenge", rowsLeft=left)
        if i == len(answers):
            return dict(item, candidate=label, phase="challenge", status="query", rowsLeft=left)
        left -= len(item["edits"])
        if answers[i] != item["expected"]:
            if i+1 != len(answers):
                raise ValueError("answer after contradiction")
            return dict(status="contradicted", candidate=label, expected=item["expected"],
                        actual=answers[i], rowsLeft=left, phase="challenge")
        history.append((apply(rows, item["edits"]), answers[i]))
        i += 1


if __name__ == "__main__":
    import argparse
    import json
    from budget import Budget
    from hypotheses import build, generate
    from structural import Structural
    parser = argparse.ArgumentParser(description="Replay the three-student example in challenge_02.md")
    parser.add_argument("answers", nargs="*", type=Fraction)
    args = parser.parse_args()
    rows = [["0", 24], ["1", 35], ["2", 36]]
    src = 'df.groupby("studentId")["score"].mean().ge(53).mean()'
    model = Structural(build(src, rows, "inverse"), rows, generate(src))
    result = diagnose(Budget(model, 4, unique_first=True), rows, Fraction(0), args.answers)
    print(json.dumps(result, default=str, indent=2))
