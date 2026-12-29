"""Probe whether an old extremum survives changes to the suffix."""
from collections import defaultdict


def probe(rows, label, history, left, allow_replace=False):
    op, cutoff = label.split(">=")
    if not left or op not in ("min", "max"):
        return None
    t = int(cutoff)
    neutral = 100 if op == "min" else 0
    if t == 0:
        return None

    def decisive(x):
        return x < t if op == "min" else x >= t

    indices = defaultdict(list)
    for i, (s, _) in enumerate(rows):
        indices[s].append(i)
    seen = {tuple(map(tuple, table)) for table, _ in history}
    best = (0, 0)
    result = None
    for s, ids in indices.items():
        values = [rows[i][1] for i in ids]
        blockers = [i for i,x in enumerate(values) if decisive(x)]
        if not blockers:
            continue
        extreme = (min if op=="min" else max)(values)
        previous = len(values)-1-blockers[-1]
        # Remove decisive values from right to left, keeping an original extremum.
        for count in range(min(left, len(blockers)-1)+1 if allow_replace else 1):
            end = blockers[-1-count]
            if extreme not in values[:end+1]:
                break
            updates = [dict(op="replace", index=ids[j], row=[s,neutral])
                       for j in blockers[len(blockers)-count:]]
            for extra in range(left-count+1):
                edits = updates + [dict(op="append", row=[s,neutral]) for _ in range(extra)]
                if not edits:
                    continue
                suffix = len(values)-1-end+extra
                rank = (suffix-previous, -len(edits))
                if rank <= best:
                    continue
                from structural import apply
                if tuple(map(tuple, apply(rows, edits))) in seen:
                    continue
                best = rank
                result = dict(method="extremum", edits=edits, expected=history[0][1],
                              student=s, preserved=extreme, windows=[previous+1, suffix])
    return result
