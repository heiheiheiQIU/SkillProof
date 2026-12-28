"""Compare deterministic witnesses and actual candidate checks on the baseline tables."""
from collections import defaultdict
from coverage_audit import cover, outputs
from experiments.baseline import tables


def run():
    totals = defaultdict(list)
    for task, _, _, _, rows in tables():
        missed = set(outputs(rows, task)[1])
        counts = []
        results = []
        for exhaustive in (True, False):
            trace = []
            results.append(cover(task, rows, missed, exhaustive=exhaustive, trace=trace))
            counts.append(len(trace))
        if results[0] != results[1]:
            raise AssertionError((task, rows, results))
        totals[task].append(counts)
    for task, pairs in totals.items():
        old, new = map(sum, zip(*pairs))
        print(task, len(pairs), old, new, f"{new/len(pairs):.2f} per table",
              f"{1-new/old:.2%} fewer probes")


if __name__ == "__main__":
    run()
