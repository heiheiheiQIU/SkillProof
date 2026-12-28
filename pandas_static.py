"""Bounded structural recognition. Never import or execute submitted snippets."""
import ast
import json
import sys

from pandas_flow import classify
from stat_rules import MEAN_SCORE, LAST_SCORE
from adaptive import search
import order_boundary
from stat_rules import MAX_ORDER
from pandas_evidence import evidence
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
    return _recognize(source, {})


def _recognize(source, context):
    if not isinstance(source, str) or not source.strip() or len(source) > 2048:
        return {"status": "invalid", "error": "expected 1..2048 characters"}
    try:
        statements = ast.parse(source.strip()).body
        if not 1 <= len(statements) <= 16:
            return {"status": "unsupported", "reason": "statement_count"}
        context["statements"] = statements
        key = classify(statements, context.setdefault("states", {}))
    except KeyError:
        return {"status": "unsupported", "reason": "unknown_expression"}
    except (SyntaxError, ValueError, RecursionError, OverflowError):
        return {"status": "invalid", "error": "syntax or nesting"}
    return {"status": "recognized", "taskId": key[0], "candidate": key[1]}


def analyze(source, data, *, reveal=False, repair=False):
    context = {}
    match = _recognize(source, context)
    if match["status"] != "recognized":
        return match
    if not isinstance(data, dict):
        return {"status": "invalid", "error": "object required"}
    if data.get("taskId") != match["taskId"]:
        return {"status": "unsupported", "reason": "task_mismatch"}
    payload = {**data, "candidate": match["candidate"]}
    evaluation = evaluate(payload, reveal=reveal)
    result = {"recognition": match, "evaluation": evaluation}
    if (reveal and evaluation["status"] in ("distinguished", "same_on_input")
            and payload["target"] != payload["candidate"]):
        result["evidence"] = evidence(source, context["statements"], context["states"],
                                      payload, evaluation)
        sequences = {}
        if payload["target"] == BUYER and payload["candidate"] in (ORDER, MAX_ORDER):
            edge = order_boundary.search(payload)
            result["decisionBoundary"] = edge
            for side in ("lower", "tie", "upper"):
                if edge.get(side):
                    sequences["boundary_" + side] = payload["before"] + [edge[side]["row"]]
        if payload["candidate"] in (MEAN_SCORE, LAST_SCORE):
            plan = search(payload["candidate"], payload["before"])
            result["adaptive"] = plan
            if plan["minimumRows"]:
                sequences["adaptive"] = payload["before"] + plan["edits"]
            if plan["control"]:
                sequences["control"] = payload["before"] + plan["control"]["edits"]
        if evaluation["suggestedRow"] is not None:
            probe = {"op": "append", "row": evaluation["suggestedRow"]}
            result["counterexample"] = evaluate({**payload, "edit": probe})
        if repair:
            from pandas_repair import propose
            result["repair"] = propose(source, payload, result["evidence"],
                                       evaluation["suggestedRow"], sequences=sequences)
    return result


if __name__ == "__main__":
    from demo import example
    repair = sys.argv[2:] == ["--repair"]
    if len(sys.argv) != 2 + int(repair) or sys.argv[1] not in ("orders", "exams"):
        sys.exit("usage: python -m pandas_static orders|exams [--repair] < expression.txt")
    print(json.dumps(analyze(sys.stdin.read(2049), example(sys.argv[1]), reveal=True, repair=repair), indent=2))
