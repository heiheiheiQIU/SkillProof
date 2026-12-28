"""Optional offline audit of a fixed set of alternative counting rules."""
from fractions import Fraction
from itertools import combinations

from skillproof import BUYER, ORDER, STUDENT, ATTEMPT, evaluate, metrics, serialize


def outputs(rows, task):
    values, _ = metrics(rows, task)
    if task == "SP-01":
        alternatives = {"perOrder": values[ORDER]}
        for label, index in (("firstOrder", 0), ("lastOrder", -1)):
            result = {}
            for channel in ("A", "B"):
                amounts = {}
                for _, c, buyer, amount in rows:
                    if c == channel:
                        amounts.setdefault(buyer, []).append(amount)
                result[channel] = Fraction(sum(v[index] for v in amounts.values()), len(amounts))
            alternatives[label] = result
        return values[BUYER], alternatives

    scores = {}
    for student, score in rows:
        scores.setdefault(student, []).append(score)
    alternatives = {"perAttempt": values[ATTEMPT]}
    for label, index in (("firstAttempt", 0), ("lastAttempt", -1)):
        alternatives[label] = Fraction(sum(v[index] >= 60 for v in scores.values()), len(scores))
    return values[STUDENT], alternatives


def observed(rows, task):
    target, alternatives = outputs(rows, task)
    return {name for name, value in alternatives.items() if value != target}


def additions(task, rows):
    if task == "SP-02":
        for student in sorted({s for s, _ in rows}):
            for score in (0, 59, 60, 100):
                yield [student, score]
    else:
        used = {r[0] for r in rows}
        oid = next(f"extra{i}" for i in range(len(rows)+1) if f"extra{i}" not in used)
        for c, buyer in sorted({(r[1], r[2]) for r in rows}):
            for amount in (1, 500, 4000, 10000):
                yield [oid, c, buyer, amount]


def representatives(task, rows):
    """First witness per equivalent edit, in the original pool order."""
    if task == "SP-01":
        yield from additions(task, rows)
        return
    # For existing students the first score stays fixed. The possible changes
    # depend only on ever passed, latest pass and the appended pass bit.
    latest = {}
    passed = set()
    for student, score in rows:
        latest[student] = score >= 60
        if latest[student]:
            passed.add(student)
    seen = set()
    for student in sorted(latest):
        key = (student in passed, latest[student])
        if key not in seen:
            seen.add(key)
            yield [student, 0]
            yield [student, 60]


def cover(task, rows, missed, *, exhaustive=False, trace=None):
    """Smallest set covering all reachable misses in this finite pool."""
    if not missed:
        return [], []
    witnesses = {}
    candidates = additions if exhaustive else representatives
    for row in candidates(task, rows):
        if trace is not None:
            trace.append(row)
        hits = frozenset(observed(rows + [row], task) & missed)
        if hits:
            if not exhaustive and hits == missed:
                return [row], []
            witnesses.setdefault(hits, row)
    reachable = set().union(*witnesses)
    for size in range(len(witnesses)+1):
        for choice in combinations(witnesses, size):
            if set().union(*choice) == reachable:
                return [witnesses[key] for key in choice], sorted(missed - reachable)


def audit(data, prior=()):
    """Prior tables are independent raw inputs with the same confirmed task schema."""
    if not isinstance(prior, (list, tuple)) or len(prior) > 32:
        raise ValueError("prior: expected at most 32 tables")
    result = evaluate(data)
    if result["status"] not in ("same_on_input", "distinguished"):
        return result
    task, rows = data["taskId"], data["before"]
    if data["target"] != (BUYER if task == "SP-01" else STUDENT):
        return {"status": "unsupported"}
    known = observed(rows, task)
    for i, table in enumerate(prior):
        # Reuse v1 validation with a fresh legal edit; the edit is never scored.
        if not isinstance(table, list):
            raise ValueError(f"prior[{i}]")
        probe = ["probe", 60]
        if task == "SP-01":
            ids = {r[0] for r in table if isinstance(r, list) and r and isinstance(r[0], str)}
            probe = [next(f"p{j}" for j in range(len(ids)+1) if f"p{j}" not in ids), "A", "probe", 1]
        check = evaluate({**data, "before": table, "edit": {"op": "append", "row": probe}})
        if check["status"] not in ("same_on_input", "distinguished"):
            raise ValueError(f"prior[{i}]: {check['status']}")
        known |= observed(table, task)

    edited = rows + [data["edit"]["row"]]
    target, alternatives = outputs(edited, task)
    hits = {name for name, value in alternatives.items() if value != target}
    missed = set(alternatives) - known - hits
    extra, unreachable = cover(task, rows, missed)
    return dict(status="ok", previous=sorted(known), new=sorted(hits-known),
                remaining=sorted(missed), suggestedTests=extra, outsidePool=unreachable,
                expected=serialize(target), alternatives={k: serialize(v) for k, v in alternatives.items()})


if __name__ == "__main__":
    import json
    from demo import example
    for name in ("orders", "exams"):
        data = example(name)
        prior = []
        if name == "orders":
            rows = data["before"]
            prior = [rows[::-1], [[*r[:3], 2*r[3]] for r in rows],
                     [[*rows[0][:3], 12000], *rows[1:]]]
        print(name, json.dumps(audit(data, prior), indent=2))
