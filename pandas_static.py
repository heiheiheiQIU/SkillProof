"""Bounded structural recognition. Never import or execute submitted snippets."""
import ast
import json
import sys

from pandas_flow import classify
from skillproof import ATTEMPT, BUYER, ORDER, STUDENT, evaluate

CHANNEL = 'df.groupby("channel")["amountFen"]'
TOTAL = 'df.groupby(["channel", "buyerId"])["amountFen"].sum()'
BEST = 'df.groupby("studentId")["score"].max()'
PATTERNS = {
    ("SP-01", ORDER): [CHANNEL + ".mean()", CHANNEL + '.agg("mean")',
                       CHANNEL + ".sum() / " + CHANNEL + ".count()"],
    ("SP-01", BUYER): [TOTAL + '.groupby(level="channel").mean()',
                       TOTAL + '.groupby(level=0).mean()',
                       CHANNEL + '.sum() / df.groupby("channel")["buyerId"].nunique()'],
    ("SP-02", ATTEMPT): ['(df["score"] >= 60).mean()', 'df["score"].ge(60).mean()'],
    ("SP-02", STUDENT): [f"({BEST} >= 60).mean()", BEST + ".ge(60).mean()"],
}


def recognize(source):
    if not isinstance(source, str) or not source.strip() or len(source) > 2048:
        return {"status": "invalid", "error": "expected 1..2048 characters"}
    try:
        statements = ast.parse(source.strip()).body
        if not 1 <= len(statements) <= 16:
            return {"status": "unsupported", "reason": "statement_count"}
        key = classify(statements)
    except KeyError:
        return {"status": "unsupported", "reason": "unknown_expression"}
    except (SyntaxError, ValueError, RecursionError, OverflowError):
        return {"status": "invalid", "error": "syntax or nesting"}
    return {"status": "recognized", "taskId": key[0], "candidate": key[1]}


def analyze(source, data, *, reveal=False):
    match = recognize(source)
    if match["status"] != "recognized":
        return match
    if not isinstance(data, dict):
        return {"status": "invalid", "error": "object required"}
    if data.get("taskId") != match["taskId"]:
        return {"status": "unsupported", "reason": "task_mismatch"}
    payload = {**data, "candidate": match["candidate"]}
    return {"recognition": match, "evaluation": evaluate(payload, reveal=reveal)}


if __name__ == "__main__":
    from demo import example
    if len(sys.argv) != 2 or sys.argv[1] not in ("orders", "exams"):
        sys.exit("usage: python -m pandas_static orders|exams < expression.txt")
    print(json.dumps(analyze(sys.stdin.read(2049), example(sys.argv[1]), reveal=True), indent=2))
