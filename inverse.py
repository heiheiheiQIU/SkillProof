"""Exact output-pattern representatives for one or two integer score edits."""
from collections import defaultdict


def cutoff(history, op, t):
    """Lowest passing append in 0..100; 101 means no append passes."""
    if op == "first":
        return 0 if history[0] >= t else 101
    if op == "last":
        return t
    if op == "max":
        return 0 if max(history) >= t else t
    if op == "min":
        return 101 if min(history) < t else t
    if op == "mean":
        return min(101, max(0, (len(history)+1)*t - sum(history)))
    if op != "median":
        raise ValueError("unsupported aggregation")
    v = sorted(history)
    k = len(v)//2
    # Odd history: the middle pair sums to v[k] plus the clamped append.
    odd = len(v) % 2
    needed = 2*t - v[k] if odd else t
    low = v[k-1] if k else 0
    high = v[k+odd] if k else 100
    return 0 if needed <= low else 101 if needed > high else needed


def representatives(history, specs, size):
    """Each attainable pass vector once per student and length."""
    if size not in (1, 2):
        raise ValueError("expected one or two rows")
    seen = set()
    for prefix in ([()] if size == 1 else ((x,) for x in range(101))):
        prior = tuple(history) + prefix
        events = {0: 0}
        for i, (op, t) in enumerate(specs):
            x = cutoff(prior, op, t)
            if x <= 100:
                events[x] = events.get(x, 0) | (1 << i)
        mask = 0
        for x in sorted(events):
            mask |= events[x]
            if mask not in seen:
                seen.add(mask)
                yield prefix + (x,)


def generator(rows, specs):
    histories = defaultdict(list)
    for key, score in rows:
        histories[key].append(score)
    return lambda key, size: representatives(histories[key], specs, size)
