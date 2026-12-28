"""Shortest append-only witness for ever passed vs passed in last k attempts."""
import argparse
import ast
import sys
import json
from collections import defaultdict
from fractions import Fraction

from skillproof import ATTEMPT, STUDENT, TASKS, metrics, serialize, validate


def compare(rows, k):
    records = defaultdict(list)
    for student, score in rows:
        records[student].append(score)
    passed = sum(max(scores[-k:]) >= 60 for scores in records.values())
    actual = Fraction(passed, len(records))
    expected = metrics(rows, "SP-02")[0][STUDENT]
    return {"candidate": serialize(actual), "target": serialize(expected),
            "different": actual != expected}


def search(rows, k=2):
    """Rows are in chronological order. Existing students only, 1 <= k <= 8."""
    if type(k) is not int or not 1 <= k <= 8:
        raise ValueError("window must be an integer in 1..8")
    # Use the existing schema validator only for the input table.
    status = validate(dict(schemaVersion=1, taskId="SP-02", columns=TASKS["SP-02"][0],
                           before=rows, edit={"op": "append", "row": ["probe", 0]},
                           candidate=ATTEMPT, target=STUDENT))
    if status:
        raise ValueError(status)
    trailing = {}
    for student, score in rows:
        if score >= 60:
            trailing[student] = 0
        elif student in trailing:
            trailing[student] += 1
    # A student without a pass first needs one pass, then k failures.
    length, student = min((max(0, k - trailing.get(s, -1)), s) for s, _ in rows)
    edits = ([[student, 60]] if student not in trailing else [])
    edits.extend([student, 59] for _ in range(length - len(edits)))
    return {"status": "already_different" if not length else "distinguished",
            "window": k, "student": student, "trailingFailures": trailing.get(student),
            "minimumRows": length, "edits": edits,
            "prefixes": [compare(rows + edits[:i], k) for i in range(length + 1)]}


def from_code(source, rows):
    """Match one exact Pandas idiom, allowing formatting differences."""
    if not isinstance(source, str) or len(source) > 2048:
        return {"status": "invalid"}
    try:
        tree = ast.parse(source.strip(), mode="eval")
        shape = ast.dump(tree)
    except (ValueError, SyntaxError, RecursionError, OverflowError):
        return {"status": "invalid"}
    for k in range(1, 9):
        expr = (f'df.groupby("studentId").tail({k})'
                '.groupby("studentId")["score"].max().ge(60).mean()')
        if shape == ast.dump(ast.parse(expr, mode="eval")):
            return search(rows, k)
    return {"status": "unsupported"}


if __name__ == "__main__":
    from demo import example
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--stdin", action="store_true")
    mode.add_argument("--window", type=int, default=2)
    args = parser.parse_args()
    rows = example("exams")["before"]
    result = from_code(sys.stdin.read(2049), rows) if args.stdin else search(rows, args.window)
    print(json.dumps(result, indent=2))
