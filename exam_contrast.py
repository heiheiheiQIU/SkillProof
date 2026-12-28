"""Experimental one-record-per-student selector, independent of mutation labels."""


def contrast(rows, pool):
    """Prefer a pass transition in each direction, then maximize score change."""
    scores = dict(rows)
    if len(scores) != len(rows):
        raise ValueError("expected one original score per student")
    changes = {}
    for row in pool:
        student, score = row
        old = scores[student]
        direction = (old >= 60, score >= 60)
        if direction[0] != direction[1]:
            changes.setdefault(direction, []).append(row)

    def gap(row):
        return abs(scores[row[0]] - row[1])

    result = []
    for key in ((False, True), (True, False)):
        if key in changes:
            result.append(max(changes[key], key=gap))
    if len(result) < 2:
        remaining = [r for r in pool if r not in result]
        if remaining:
            result.append(max(remaining, key=gap))
    return result


def supplement(rows, pool, chosen):
    """Keep the original witnesses and use spare capacity for unseen transitions."""
    if len(chosen) >= 2:
        return list(chosen)
    candidates = contrast(rows, pool)
    scores = dict(rows)

    def transition(row):
        return (scores[row[0]] >= 60, row[1] >= 60)

    seen = {transition(r) for r in chosen}
    extra = [r for r in candidates if transition(r) not in seen]
    return list(chosen) + extra[:2-len(chosen)]
