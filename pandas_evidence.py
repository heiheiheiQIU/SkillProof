"""Source evidence for already validated straight-line programs."""
import ast
from stat_rules import RULES

from skillproof import ATTEMPT, BUYER, ORDER, STUDENT

UNITS = {ORDER: "订单", BUYER: "渠道内去重买家", ATTEMPT: "考试记录", STUDENT: "学生"}
WHY = {
    ORDER: "按订单数作分母，复购会增加分母。",
    BUYER: "按渠道内买家人数作分母，同一买家复购不会增加人数。",
    ATTEMPT: "每次考试都参与平均，同一人可被计入多次。",
    STUDENT: "每人只看最高分，曾经及格就算通过。",
}


for key, rule in RULES.items():
    UNITS[key] = rule.unit
    WHY[key] = rule.explanation


def evidence(source, statements, states, data, evaluation):
    candidate, target = data["candidate"], data["target"]
    definitions = {s.targets[0].id: s.value for s in statements if isinstance(s, ast.Assign)}
    normalized = source.replace("\r\n", "\n").replace("\r", "\n")
    prefix = normalized[:len(normalized)-len(normalized.lstrip())]
    line_offset = prefix.count("\n")
    needed = set()
    steps = []
    for stmt in reversed(statements):
        name = stmt.targets[0].id if isinstance(stmt, ast.Assign) else None
        if stmt is not statements[-1] and name not in needed:
            continue
        needed.update(n.id for n in ast.walk(stmt.value) if isinstance(n, ast.Name))
        steps.append({"line": stmt.lineno + line_offset, "name": name, "state": states[name] if name else candidate})

    def resolve(node):
        while isinstance(node, ast.Name):
            node = definitions[node.id]
        return node

    node = resolve(statements[-1].value)
    if isinstance(node, ast.BinOp):
        node = resolve(node.right)
    elif candidate == STUDENT or (candidate in RULES and RULES[candidate].task == "SP-02"):
        flags = resolve(node.func.value)
        node = resolve(flags.left if isinstance(flags, ast.Compare) else flags.func.value)
    elif candidate == BUYER or candidate in RULES:
        grouped = resolve(node.func.value)
        node = resolve(grouped.func.value)

    # AST columns are UTF-8 byte offsets. Expose Unicode character positions.
    lines = normalized.split("\n")

    def position(line, offset):
        absolute = line + line_offset
        leading = prefix.rsplit("\n", 1)[-1] if line == 1 else ""
        size = len(leading.encode()) + offset
        return [absolute, len(lines[absolute-1].encode()[:size].decode())]

    start = position(node.lineno, node.col_offset)
    end = position(node.end_lineno, node.end_col_offset)
    return {"start": start, "end": end, "expression": ast.get_source_segment(source.strip(), node),
            "steps": list(reversed(steps)), "candidateUnit": UNITS[candidate],
            "targetUnit": UNITS[target], "explanation": WHY[candidate],
            "beforeDifferent": evaluation["beforeDifferent"],
            "editDifferent": evaluation["status"] == "distinguished"}
