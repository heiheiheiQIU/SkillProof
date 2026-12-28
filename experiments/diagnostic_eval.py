"""Compare adaptive and best common-order testing with early stopping."""
from collections import Counter
from itertools import product
from diagnosis import Fraction, LABELS, Planner


def replay(planner, rows, index):
    # Independent oracle for one original score per student.
    answers = []
    count = 0
    for _ in LABELS:
        step = planner.next_test(planner.base[index], answers)
        if step["status"] != "query":
            assert LABELS[index] in step["remaining"]
            return count, step["status"]
        edits = step["edits"]
        count += len(edits)
        original = dict(rows)[edits[0][0]]
        scores = [original] + [v for _, v in edits]
        others = sum(v >= 60 for s, v in rows if s != edits[0][0])
        passed = (max(scores)>=60, None, original>=60, scores[-1]>=60,
                  sum(scores)>=60*len(scores), max(scores[-2:])>=60, max(scores[-3:])>=60)
        if index == 1:
            answers.append(Fraction(others+sum(v>=60 for v in scores), len(rows)+len(edits)))
        else:
            answers.append(Fraction(others+passed[index], len(rows)))
    raise AssertionError("policy failed to terminate")


def run():
    stats = Counter()
    for x, y in product((0, 40, 59, 60, 80, 100), repeat=2):
        rows = [["A", x], ["B", y]]
        planner = Planner(rows)
        adaptive, fixed = planner.costs(planner.base[0])
        total = 0
        for index in planner.all:
            count, status = replay(planner, rows, index)
            stats[status] += 1
            total += count
        assert adaptive * len(LABELS) == total and adaptive <= fixed
        stats["adaptiveRows"] += total
        stats["fixedRows"] += int(fixed * len(LABELS))
        stats["improved" if adaptive < fixed else "tied"] += 1
    return dict(stats)


if __name__ == "__main__":
    print(run())
