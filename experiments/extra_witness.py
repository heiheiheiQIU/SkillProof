"""Post-hoc oracle bound, explicitly uses the hidden rule. Not a live policy."""
import csv
import json
from collections import Counter
from functools import lru_cache
from experiments.generalization import ROOT, observe


def run():
    tables = {c["id"]: c for c in map(json.loads, (ROOT/"holdout_cases.jsonl").read_text().splitlines())}

    @lru_cache(None)
    def witness(key, hidden, remaining):
        case = tables[key]
        rows = case["rows"]
        op, t = remaining.split(">=")
        for s in sorted(dict(rows)) + ["fresh"]:
            for x in range(101):
                r = [[s, x]]
                for table, mode in ((rows + r, "append"), (r + rows, "prepend")):
                    a = observe(table, hidden, case["threshold"])
                    b = observe(table, op, int(t))
                    if a != b:
                        return mode, s, x, str(a), str(b)
        return None

    counts = Counter()
    with (ROOT/"generalization_01.csv").open() as f:
        for r in csv.DictReader(f):
            if (r["strategy"],r["domain"],r["status"]) != ("full","out","identified"):
                continue
            if int(r["spent"]) == 4:
                counts["no_budget"] += 1
            elif witness(r["id"], r["hidden"], r["remaining"]):
                counts["witness"] += 1
            else:
                counts["no_single"] += 1
    print(counts)
    print(witness("47-3-extreme", "majority", "min>=47"))


if __name__ == "__main__":
    run()
