"""Abstract interpretation for the two fixed SkillProof schemas."""
import ast
from skillproof import ATTEMPT, BUYER, ORDER, STUDENT

FINAL = {ORDER: "SP-01", BUYER: "SP-01", ATTEMPT: "SP-02", STUDENT: "SP-02"}
COLUMNS = {
    ("by_channel", "amountFen"): "orders",
    ("by_channel", "buyerId"): "buyers",
    ("by_channel_buyer", "amountFen"): "buyer_orders",
    ("by_student", "score"): "attempts",
    ("frame", "score"): "score",
}
AGG = {
    ("orders", "mean"): ORDER,
    ("orders", "sum"): "revenue",
    ("orders", "count"): "order_count",
    ("buyers", "nunique"): "buyer_count",
    ("buyer_orders", "sum"): "buyer_totals",
    ("totals_by_channel", "mean"): BUYER,
    ("attempts", "max"): "best_score",
    ("pass_flags", "mean"): ATTEMPT,
    ("student_flags", "mean"): STUDENT,
}
FLAGS = {"score": "pass_flags", "best_score": "student_flags"}


def literal(node):
    if isinstance(node, ast.Constant) and type(node.value) in (str, int):
        return node.value
    raise KeyError("literal")


def group(state, call):
    if state == "buyer_totals" and not call.args and len(call.keywords) == 1:
        kw = call.keywords[0]
        if kw.arg == "level" and literal(kw.value) in ("channel", 0):
            return "totals_by_channel"
    if state == "frame" and len(call.args) == 1 and not call.keywords:
        arg = call.args[0]
        keys = tuple(map(literal, arg.elts)) if isinstance(arg, ast.List) else (literal(arg),)
        return {("channel",): "by_channel", ("studentId",): "by_student",
                ("channel", "buyerId"): "by_channel_buyer"}[keys]
    raise KeyError("group")


def infer(node, env):
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Subscript):
        return COLUMNS[infer(node.value, env), literal(node.slice)]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        if infer(node.left, env) == "revenue":
            return {"buyer_count": BUYER, "order_count": ORDER}[infer(node.right, env)]
    if (isinstance(node, ast.Compare) and len(node.ops) == 1
            and isinstance(node.ops[0], ast.GtE) and literal(node.comparators[0]) == 60):
        return FLAGS[infer(node.left, env)]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        state = infer(node.func.value, env)
        method = node.func.attr
        if method == "groupby":
            return group(state, node)
        if not node.keywords:
            if not node.args:
                return AGG[state, method]
            if len(node.args) == 1:
                arg = literal(node.args[0])
                if method == "agg":
                    return AGG[state, arg]
                if method == "ge" and arg == 60:
                    return FLAGS[state]
    raise KeyError("operation")


def classify(statements, states=None):
    env = {"df": "frame"}
    for i, stmt in enumerate(statements):
        last = i == len(statements) - 1
        if last and isinstance(stmt, ast.Expr):
            state = infer(stmt.value, env)
        elif (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
              and isinstance(stmt.targets[0], ast.Name)):
            name = stmt.targets[0].id
            if name in env or (name == "result") != last or name == "__debug__":
                raise KeyError("assignment")
            state = env[name] = infer(stmt.value, env)
        else:
            raise KeyError("statement")
    if states is not None:
        states.update(env)
    return FINAL[state], state
