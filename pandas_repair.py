"""Opt-in source suggestions for the two standard learning goals."""
import ast
from stat_rules import RULES
import math

from pandas_static import _recognize
from skillproof import BUYER, STUDENT, metrics

REGRESSION = {
    BUYER: [
        [["1", "A", "x", 1], ["2", "B", "x", 100], ["3", "A", "x", 99]],
        [["1", "A", "x", 5], ["2", "B", "y", 2], ["3", "B", "z", 3],
         ["4", "B", "y", 7]],
    ],
    STUDENT: [
        [["a", 59], ["a", 60], ["b", 59]],
        [["a", 100], ["b", 0], ["a", 0], ["a", 59]],
    ],
}


def _compute(node, env):
    # Only called on trees validated by pandas_flow. No dynamic attribute lookup.
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Attribute):
        return _compute(node.value, env)[node.attr]
    if isinstance(node, ast.Subscript):
        return _compute(node.value, env)[node.slice.value]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _compute(node.left, env) / _compute(node.right, env)
    if isinstance(node, ast.Compare) and isinstance(node.ops[0], ast.GtE):
        return _compute(node.left, env) >= node.comparators[0].value
    if isinstance(node, ast.Compare) and isinstance(node.ops[0], ast.Gt):
        return _compute(node.left, env) > node.comparators[0].value
    if not isinstance(node, ast.Call):
        raise ValueError("unsupported operation")
    obj = _compute(node.func.value, env)
    method = node.func.attr
    if method == "groupby":
        if node.keywords and node.keywords[0].arg == "level":
            return obj.groupby(level=node.keywords[0].value.value)
        arg = node.args[0]
        if isinstance(arg, ast.List):
            keys = [v.value for v in arg.elts]
        elif isinstance(arg, ast.Constant):
            keys = arg.value
        else:
            keys = _compute(arg, env)
        return obj.groupby(keys, sort=node.keywords[0].value.value if node.keywords else True)
    if method == "ge":
        return obj.ge(node.args[0].value)
    if method == "agg":
        method = node.args[0].value
    return {"last": lambda: obj.last(), "any": lambda: obj.any(), "sum": lambda: obj.sum(), "mean": lambda: obj.mean(),
            "count": lambda: obj.count(), "nunique": lambda: obj.nunique(),
            "max": lambda: obj.max()}[method]()


def _check(statements, df, expected):
    env = {"df": df}
    for stmt in statements:
        value = _compute(stmt.value, env)
        if isinstance(stmt, ast.Assign):
            env[stmt.targets[0].id] = value
    if isinstance(expected, dict):
        return (set(value.index) == set(expected) and
                all(value[k] == float(v) for k, v in expected.items()))
    return math.isclose(value, float(expected), abs_tol=1e-15, rel_tol=0)


def _verify(context, data, suggested, *, sequences=None):
    try:
        import pandas as pd
    except ImportError:
        return {"status": "unverified", "reason": "pandas_unavailable"}
    target = data["target"]
    rows = data["before"]
    cases = {"original": rows, "edit": rows + [data["edit"]["row"]]}
    if suggested is not None and suggested != data["edit"]["row"]:
        cases["suggested"] = rows + [suggested]
    if sequences:
        cases.update(sequences)
    for i, table in enumerate(REGRESSION[target], 1):
        cases[f"regression{i}"] = table
    checks = {}
    for label, table in cases.items():
        df = pd.DataFrame(table, columns=data["columns"])
        expected = metrics(table, data["taskId"])[0][target]
        try:
            checks[label] = bool(_check(context["statements"], df, expected))
        except (KeyError, ValueError, TypeError, AttributeError):
            return {"status": "unverified", "reason": "incompatible_operations"}
    return {"status": "passed" if all(checks.values()) else "failed", "checks": checks}


def propose(source, data, evidence, suggested, *, sequences=None):
    target = data["target"]
    if target not in REGRESSION:
        return {"status": "unsupported_target"}
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    def offset(pos):
        line, col = pos
        return sum(len(s)+1 for s in lines[:line-1]) + col

    start, end = offset(evidence["start"]), offset(evidence["end"])
    normalized = "\n".join(lines)
    if "#" in normalized[start:end]:
        return {"status": "manual_review"}
    rule = RULES.get(data["candidate"])
    if rule:
        original = ast.parse("(" + normalized[start:end] + ")", mode="eval").body
        options = [ast.unparse(original.func.value) + "." + rule.correction + "()"]
    elif target == BUYER:
        denominator = 'df.groupby("channel")["buyerId"].nunique()'
        options = [denominator, 'df.groupby("channel")["amountFen"].sum() / ' + denominator]
    else:
        options = ['df.groupby("studentId")["score"].max().ge(60).mean()']
    for replacement in options:
        patched = normalized[:start] + replacement + normalized[end:]
        context = {}
        if _recognize(patched, context).get("candidate") != target:
            continue
        return {"status": "proposed", "replacement": replacement,
                "verification": _verify(context, data, suggested, sequences=sequences)}
    return {"status": "manual_review"}
