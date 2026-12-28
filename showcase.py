"""Offline, fully revealed instructor demo. No HTTP or Android dependency."""
import argparse
import json
from pathlib import Path

from coverage_audit import audit
from demo import example
from pandas_static import analyze, _recognize
from pandas_repair import _verify
from skillproof import validate, STUDENT, ATTEMPT
from window_search import from_code

SCENES = {
    "orders": ("orders", """g = df.groupby("channel")
amount = g["amountFen"]
numerator = amount.sum()
denominator = amount.count()
result = numerator / denominator"""),
    "exams": ("exams", 'df["score"].ge(60).mean()'),
    "window": ("exams", 'df.groupby("studentId").tail(2).groupby("studentId")["score"].max().ge(60).mean()'),
}


def inspect_case(source, data):
    """Explicit reveal only. Preserve ordinary v1 evaluation semantics."""
    result = analyze(source, data, reveal=True, repair=True)
    if "evaluation" in result:
        status = result["evaluation"]["status"]
        if status in ("distinguished", "same_on_input"):
            result["audit"] = audit({**data, "candidate": result["recognition"]["candidate"]})
        return dict(result, mode="single", status=status)
    if (result.get("reason") != "unknown_expression" or not isinstance(data, dict)
            or data.get("taskId") != "SP-02" or data.get("target") != STUDENT):
        return result
    try:
        status = validate({**data, "candidate": ATTEMPT})
    except ValueError as exc:
        return {"status": "invalid", "error": str(exc)}
    if status:
        return {"status": status}
    rows = data["before"]
    window = from_code(source, rows)
    if "edits" not in window:
        return result
    fixed = 'df.groupby("studentId")["score"].max().ge(60).mean()'
    context = {}
    if _recognize(fixed, context).get("candidate") != STUDENT:
        return {"status": "unsupported"}
    prefixes = {f"prefix{i}": rows + window["edits"][:i]
                for i in range(1, window["minimumRows"] + 1)}
    return {"mode": "window", "status": window["status"], "window": window,
            "repair": {"status": "proposed", "scope": "whole_expression",
                       "replacement": fixed,
                       "verification": _verify(context, data, None, sequences=prefixes)}}


def scenes():
    for name, (task, source) in SCENES.items():
        data = example(task)
        yield name, source, data, inspect_case(source, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--html", type=Path)
    group.add_argument("--stdin", choices=["orders", "exams"])
    args = parser.parse_args()
    if args.html:
        from showcase_report import report
        page = report(list(scenes()))
        with args.html.open("x", encoding="utf-8") as out:
            out.write(page)
        print(args.html.resolve())
    elif args.stdin:
        import sys
        print(json.dumps(inspect_case(sys.stdin.read(2049), example(args.stdin)), indent=2))
    else:
        for name, _, _, result in scenes():
            print(name, result["status"], result["repair"]["verification"]["status"])
