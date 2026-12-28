"""Exact strict decision boundaries for one repeat purchase on validated rows."""
from collections import defaultdict
from math import ceil, floor
from skillproof import BUYER, ORDER, candidate_metrics, compare, serialize
from stat_rules import MAX_ORDER

LIMIT = 100_000_000


def search(data, limit=LIMIT):
    key = data["candidate"]
    if (data["target"] != BUYER or key not in (ORDER, MAX_ORDER)
            or type(limit) is not int or not 1 <= limit <= LIMIT):
        raise ValueError("unsupported boundary search")
    rows = data["before"]
    old, groups = candidate_metrics(data, rows)
    used = {r[0] for r in rows}
    oid = next(f"edge{i}" for i in range(len(rows)+1) if f"edge{i}" not in used)
    maxima = defaultdict(int)
    for _, c, buyer, amount in rows:
        maxima[c, buyer] = max(maxima[c, buyer], amount)
    best = None
    for (c, buyer), peak in maxima.items():
        other = "B" if c == "A" else "A"
        n = groups[c]["buyers"]
        total = groups[c]["sumFen"]
        target = old[BUYER][other] * n - total
        if key == ORDER:
            crossing = old[key][other] * (groups[c]["orders"] + 1) - total
        else:
            deficit = (old[key][other] - old[key][c]) * n
            if deficit <= 0:
                continue  # already tied or ahead throughout the flat segment
            crossing = peak + deficit
        lo, hi = ceil(crossing) - 1, floor(crossing) + 1
        if lo < 1 or hi > limit or lo <= target <= hi:
            continue
        option = (hi-lo, lo, c, buyer, hi, crossing, target)
        if best is None or option < best:
            best = option
    if best is None:
        return {"status": "no_strict_pair"}

    gap, lo, c, buyer, hi, crossing, target = best
    def point(x):
        row = [oid, c, buyer, x]
        return {"row": row, "outcome": compare(data, row, old)}

    return dict(status="found", gapFen=gap, candidateTieFen=serialize(crossing),
                targetTieFen=serialize(target), lower=point(lo), upper=point(hi),
                tie=point(lo+1) if gap == 2 else None)
