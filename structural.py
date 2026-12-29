"""Choose a synthetic input transformation under a touched-row budget."""
from itertools import combinations
from fractions import Fraction
from budget import Budget
from diagnosis import split
from hypotheses import build, generate
from inverse import representatives, cutoff

BASIC = ("new", "new_pair", "prepend", "swap")
KINDS = BASIC + ("median_probe",)


def apply(rows, edits):
    kind = edits[0]["op"]
    if kind == "swap":
        i, j = [e["index"] for e in edits]
        table = list(rows)
        table[i], table[j] = table[j], table[i]
        return table
    if kind == "replace":
        table = list(rows)
        for e in edits:
            if e["op"] == "replace":
                table[e["index"]] = e["row"]
            elif e["op"] == "append":
                table.append(e["row"])
            else:
                raise ValueError("unsupported synthetic edit")
        return table
    added = [e["row"] for e in edits]
    return added + rows if kind == "prepend" else rows + added


def changes(rows, specs, kinds):
    ids = sorted({r[0] for r in rows})
    fresh = next(f"new{i}" for i in range(len(ids)+1) if f"new{i}" not in ids)
    if "new" in kinds:
        for x in sorted({0, *(t for _, t in specs)}):
            yield [dict(op="new", row=[fresh, x])]
    if "new_pair" in kinds:
        for pair in representatives([], specs, 2):
            yield [dict(op="new_pair", row=[fresh, x]) for x in pair]
    for student in ids:
        indices = [i for i, r in enumerate(rows) if r[0] == student]
        history = [rows[i][1] for i in indices]
        if "prepend" in kinds:
            # Prepending exchanges the roles of first and last.
            rev = {"first": "last", "last": "first"}
            points = {0} | {cutoff(history[::-1], rev.get(op, op), t) for op, t in specs}
            for x in sorted(points - {101}):
                yield [dict(op="prepend", row=[student, x])]
        if "swap" in kinds:
            for i, j in combinations(indices, 2):
                if i == indices[0] or j == indices[-1]:
                    yield [dict(op="swap", index=k) for k in (i, j)]


class Structural:
    def __init__(self, base, rows, specs, kinds=KINDS):
        self.base, self.labels, self.all = base.base, base.labels, base.all
        self.original = base
        tests = {part: ([dict(op="append", row=r) for r in edits], sig)
                 for part, (edits, sig) in base.tests.items()}
        for edits in changes(rows, specs, kinds):
            sig = base.predict(apply(rows, edits))
            part = split(self.all, sig)
            if len(part)>1 and (part not in tests or len(edits)<len(tests[part][0])):
                tests[part] = edits, sig
        # A new student with one or two scores always has mean == median.
        # Escalate only if cheaper signatures on this table still coincide.
        if "median_probe" in kinds:
            t = specs[0][1]
            i, j = specs.index(("mean", t)), specs.index(("median", t))
            if self.base[i] == self.base[j] and all(sig[i] == sig[j] for _, sig in tests.values()):
                used = {r[0] for r in rows}
                fresh = next(f"new{k}" for k in range(len(rows)+1) if f"new{k}" not in used)
                edits = [dict(op="median_probe", row=[fresh, x]) for x in (0, t, t)]
                sig = base.predict(apply(rows, edits))
                tests.setdefault(split(self.all, sig), (edits, sig))
        self.pool = list(tests.values())

    def _active(self, group):
        return any(len(split(group, sig)) > 1 for _, sig in self.pool)

    def explain(self, state):
        if state["status"] != "query":
            return state
        remaining = state["remaining"]
        state["breaksAppendTies"] = [
            [a, b] for a, b in combinations(remaining, 2)
            if not self.original._active((self.labels.index(a), self.labels.index(b)))
            and not any(a in branch and b in branch for branch in state["branches"].values())]
        return state


if __name__ == "__main__":
    import argparse
    import json
    from demo import example
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("observed", type=Fraction)
    parser.add_argument("answers", nargs="*", type=Fraction)
    parser.add_argument("--budget", type=int, default=4)
    args = parser.parse_args()
    rows = example("exams")["before"]
    p = Structural(build(args.source, rows, "inverse"), rows, generate(args.source))
    result = Budget(p, args.budget, unique_first=True).next_test(args.observed, args.answers)
    print(json.dumps(p.explain(result), indent=2))
