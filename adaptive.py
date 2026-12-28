"""Exact append plans for two student rules on validated SP-02 rows."""
from collections import defaultdict
from stat_rules import MEAN_SCORE, LAST_SCORE, RULES, compute
from skillproof import metrics, STUDENT, serialize


def _plan(key, scores):
    passed = max(scores) >= 60
    if key == LAST_SCORE:
        if passed and scores[-1] < 60:
            return [], None
        return ([59] if passed else [60, 59]), 60
    if key != MEAN_SCORE:
        raise ValueError("unsupported rule")
    if not passed:
        return [60], None
    needed = sum(scores) - 60 * len(scores) + 1
    if needed <= 0:
        return [], None
    size = (needed + 59) // 60
    q, r = divmod(needed, size)
    return [59-q] * r + [60-q] * (size-r), 61-q


def _pair(key, rows):
    actual = compute(RULES[key], rows)
    target = metrics(rows, "SP-02")[0][STUDENT]
    return dict(candidate=serialize(actual), target=serialize(target), different=actual != target)


def search(key, rows):
    groups = defaultdict(list)
    for student, score in rows:
        groups[student].append(score)
    options = []
    for student, scores in groups.items():
        values, twin = _plan(key, scores)
        penalty = max((abs(x-60) for x in values), default=0)
        options.append((len(values), penalty, student, values, twin))
    size, penalty, student, values, twin = min(options)
    edits = [[student, v] for v in values]
    result = dict(minimumRows=size, edits=edits, maxDistance=penalty,
                  outcome=_pair(key, rows + edits), control=None)
    if twin is not None:
        control = edits[:-1] + [[student, twin]]
        result["control"] = dict(edits=control, outcome=_pair(key, rows + control))
    return result
