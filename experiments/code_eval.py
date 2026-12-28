"""Frozen semantic fixtures. Run python -m experiments.code_eval [--check]."""
import argparse
import csv
import io
import json
from fractions import Fraction
from pathlib import Path

from demo import example
from showcase import inspect_case
from pandas_static import _recognize
from pandas_repair import _check

ROOT = Path(__file__).parent


def oracle(label, rows):
    groups = {}
    for row in rows:
        groups.setdefault(tuple(row[1:3] if len(row) == 4 else row[:1]), []).append(row[-1])
    if label in ("order", "max", "buyer"):
        out = {}
        for ch in "AB":
            lists = [v for key, v in groups.items() if key[0] == ch]
            total = sum((max if label == "max" else sum)(v) for v in lists)
            out[ch] = Fraction(total, sum(map(len, lists)) if label == "order" else len(lists))
        return out
    if label == "attempt":
        return Fraction(sum(v >= 60 for _, v in rows), len(rows))
    fn = {"student": max, "mean": lambda v: Fraction(sum(v), len(v)),
          "tail2": lambda v: max(v[-2:]), "tail3": lambda v: max(v[-3:]),
          "last": lambda v: v[-1]}[label]
    return Fraction(sum(fn(v) >= 60 for v in groups.values()), len(groups))


def extra(source, result, data):
    import pandas as pd
    fix = result["repair"]["replacement"]
    if result["mode"] == "single":
        old = result["evidence"]["expression"]
        assert source.count(old) == 1
        fix = source.replace(old, fix)
    context = {}
    if _recognize(fix, context).get("candidate") != data["target"]:
        return False
    if data["taskId"] == "SP-01":
        rows = [["a","A","p",17],["b","A","q",27],["c","B","p",2],["d","A","q",10]]
        expected = {"A": 27, "B": 2}
    else:
        rows = [["x",60],["y",59],["x",0],["x",1],["x",2],["z",80]]
        expected = Fraction(2, 3)
    return _check(context["statements"], pd.DataFrame(rows, columns=data["columns"]), expected)


def score(key, label, source):
    orders = key.startswith("O")
    target = "buyer" if orders else "student"
    data = example("orders" if orders else "exams")
    before = data["before"]
    assert oracle(label, before) == oracle(target, before)
    result = inspect_case(source, data)
    edits = []
    if result.get("mode") == "window":
        edits = result["window"]["edits"]
    elif result.get("mode") == "single":
        row = result["evaluation"]["suggestedRow"]
        if row:
            edits = [row]
    fixed = [[f"x{i}", "A", "001", 4000] if orders else ["A", 0] for i in range(3)]

    def hit(seq):
        return any(oracle(label, before + seq[:i]) != oracle(target, before + seq[:i])
                   for i in range(1, len(seq)+1))

    repair = result.get("repair", {})
    passed = repair.get("verification", {}).get("status") == "passed"
    assert len(edits) <= 3
    return [key, label, int(label != target), result["status"], int("mode" in result),
            int("evidence" in result or "window" in result), int(hit(fixed[:1])),
            int(hit(fixed)), int(hit(edits[:1])), int(hit(edits)), len(edits),
            int(passed and extra(source, result, data))]


def render():
    rows = [score(*item) for item in json.loads((ROOT/"code_cases.json").read_text("utf-8"))]
    buf = io.StringIO()
    out = csv.writer(buf, lineterminator="\n")
    out.writerow("id label wrong status recognized flagged fixed1 fixed3 search1 search3 edits verified".split())
    out.writerows(rows)
    return buf.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    path = ROOT/"code_results.csv"
    text = render()
    if parser.parse_args().check:
        if text != path.read_text("utf-8"):
            raise SystemExit("results changed")
        print("code_results.csv OK")
    else:
        path.write_text(text, encoding="utf-8")
        print(text)
