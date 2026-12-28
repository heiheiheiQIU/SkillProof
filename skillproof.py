"""SkillProof v1: deterministic evaluation over two confirmed task schemas."""
from fractions import Fraction
from stat_rules import RULES, compute

BUYER, ORDER = "mean_per_buyer", "mean_per_order"
STUDENT, ATTEMPT = "pass_per_student", "pass_per_attempt"
TASKS = {
    "SP-01": (["orderId", "channel", "buyerId", "amountFen"], BUYER, ORDER),
    "SP-02": (["studentId", "score"], STUDENT, ATTEMPT),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(data):
    require(isinstance(data, dict), "object required")
    task = data.get("taskId")
    if (type(data.get("schemaVersion")) is not int or data["schemaVersion"] != 1
            or not isinstance(task, str) or task not in TASKS):
        return "unsupported"
    columns, first, second = TASKS[task]
    require(data.get("columns") == columns, "columns")
    if data.get("target") is None:
        return "ambiguous"
    candidate = data.get("candidate")
    if isinstance(candidate, str) and candidate in RULES:
        if data["target"] != first or RULES[candidate].task != task:
            return "unsupported"
    elif data["target"] not in (first, second) or candidate not in (first, second):
        return "unsupported"
    edit = data.get("edit")
    require(isinstance(edit, dict) and edit.get("op") == "append", "edit.op")
    rows = data.get("before")
    require(isinstance(rows, list) and len(rows) <= 200, "before: max 200 rows")
    seen = set()
    for i, row in enumerate(rows + [edit.get("row")]):
        field = f"before[{i}]" if i < len(rows) else "edit.row"
        require(isinstance(row, list) and len(row) == len(columns), field)
        for name, value in zip(columns[:-1], row[:-1]):
            require(isinstance(value, str) and 0 < len(value) <= 64
                    and value.strip() == value, f"{field}.{name}")
        lo, hi = (1, 100_000_000) if task == "SP-01" else (0, 100)
        require(type(row[-1]) is int and lo <= row[-1] <= hi, field + "." + columns[-1])
        if task == "SP-01":
            require(row[1] in ("A", "B"), field + ".channel")
            require(row[0] not in seen, field + ".orderId")
            seen.add(row[0])
    if not rows or (task == "SP-01" and {r[1] for r in rows} != {"A", "B"}):
        return "insufficient"


def metrics(rows, task):
    if task == "SP-02":
        people = {s for s, _ in rows}
        passed = [s for s, score in rows if score >= 60]
        return {STUDENT: Fraction(len(set(passed)), len(people)),
                ATTEMPT: Fraction(len(passed), len(rows))}, {
                    "all": {"students": len(people), "passedStudents": len(set(passed)),
                            "attempts": len(rows), "passedAttempts": len(passed)}}
    groups = {}
    values = {BUYER: {}, ORDER: {}}
    for channel in ("A", "B"):
        subset = [r for r in rows if r[1] == channel]
        total = sum(r[3] for r in subset)
        buyers = len({r[2] for r in subset})
        groups[channel] = {"sumFen": total, "buyers": buyers, "orders": len(subset)}
        values[BUYER][channel] = Fraction(total, buyers)
        values[ORDER][channel] = Fraction(total, len(subset))
    return values, groups


def rank(value):
    if isinstance(value, Fraction):
        return None
    if value["A"] == value["B"]:
        return "tie"
    return "A_above_B" if value["A"] > value["B"] else "B_above_A"


def serialize(value):
    if isinstance(value, Fraction):
        return [value.numerator, value.denominator]
    return {k: serialize(v) for k, v in value.items()}


def relation(data, row, old, new):
    """Check a relation only when its preconditions hold."""
    candidate = data["candidate"]
    if data["taskId"] == "SP-02":
        if data["target"] == STUDENT and row[1] < 60 and any(
                s == row[0] and v >= 60 for s, v in data["before"]):
            return {"id": "passed_student_failed_again",
                    "holds": new[candidate] == old[candidate]}
    elif data["target"] == BUYER:
        _, channel, buyer, amount = row
        users = {r[2] for r in data["before"] if r[1] == channel}
        if buyer in users:
            delta = new[candidate][channel] - old[candidate][channel]
            return {"id": "repeat_buyer_increment",
                    "holds": delta == Fraction(amount, len(users))}
    return None


def candidate_metrics(data, rows):
    values, groups = metrics(rows, data["taskId"])
    key = data["candidate"]
    if key in RULES:
        values[key] = compute(RULES[key], rows)
    return values, groups


def compare(data, row, old):
    task, target, candidate = data["taskId"], data["target"], data["candidate"]
    values, groups = candidate_metrics(data, data["before"] + [row])
    expected, actual = values[target], values[candidate]
    tr, cr = rank(expected), rank(actual)
    different = expected != actual
    reason = None
    if different:
        reason = "different_denominator" if task == "SP-01" else "different_counting_unit"
        if candidate in RULES:
            reason = candidate
    return dict(status="distinguished" if different else "same_on_input",
                groups=groups, targetValue=serialize(expected), candidateValue=serialize(actual),
                targetRank=tr, candidateRank=cr, rankingReversed={tr, cr} == {"A_above_B", "B_above_A"},
                reason=reason, relation=relation(data, row, old, values))


def suggest(data, old):
    """Bounded one-row search. Prefer strict rank disagreement, then smaller values."""
    rows = data["before"]
    if data["taskId"] == "SP-02":
        ids = sorted({r[0] for r in rows})
        candidates = ([s, score] for score in (0, 59, 60, 100) for s in ids)
    else:
        used = {r[0] for r in rows}
        oid = next(f"new{i}" for i in range(len(rows)+1) if f"new{i}" not in used)
        if data["candidate"] in RULES:
            # Positive repeat orders always distinguish max from sum.
            return [oid, *rows[0][1:3], 1]
        options = []
        for c, other in (("A", "B"), ("B", "A")):
            subset = [r for r in rows if r[1] == c]
            buyer = min(r[2] for r in subset)
            total = sum(r[3] for r in subset)
            # For each definition solve (total + x) / denominator = other mean.
            amounts = {1}
            for key, denominator in ((ORDER, len(subset)+1), (BUYER, len({r[2] for r in subset}))):
                threshold = old[key][other] * denominator - total
                floor = threshold.numerator // threshold.denominator
                amounts.update((floor-1, floor, floor+1))
            options.extend([oid, c, buyer, x] for x in amounts if 1 <= x <= 100_000_000)
        candidates = sorted(options, key=lambda r: (r[-1], r[1]))
    fallback = None
    for row in candidates:
        result = compare(data, row, old)
        if result["status"] == "distinguished":
            if result["rankingReversed"] or data["taskId"] == "SP-02":
                return row
            fallback = fallback or row
    return fallback


def evaluate(data, *, reveal=False):
    """Public adapter. Only reveal hints and replay after the learner commits."""
    try:
        status = validate(data)
    except ValueError as error:
        return {"status": "invalid", "error": str(error)}
    if status:
        return {"status": status}
    old, groups = candidate_metrics(data, data["before"])
    target, candidate = data["target"], data["candidate"]
    row = data["edit"]["row"]
    result = compare(data, row, old)
    result.update(schemaVersion=1, taskId=data["taskId"], beforeGroups=groups,
                  beforeDifferent=old[target] != old[candidate],
                  beforeTarget=serialize(old[target]), beforeCandidate=serialize(old[candidate]))
    if reveal:
        result["suggestedRow"] = None if result["beforeDifferent"] else suggest(data, old)
        result["replay"] = compare({**data, "candidate": target}, row, old)
    return result
