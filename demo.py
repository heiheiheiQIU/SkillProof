"""Offline demo and stdin JSON bridge."""
import argparse
import json
import sys
from pathlib import Path

from skillproof import evaluate


def example(name):
    path = Path(__file__).parent / "cases" / (name + ".json")
    return json.loads(path.read_text(encoding="utf-8"))


def baseline_checks(data):
    """Four legacy tests: every buyer has one order."""
    from skillproof import metrics
    rows = data["before"]
    doubled = [[*r[:3], r[3]*2] for r in rows]
    changed = [[*rows[0][:3], 12000], *rows[1:]]
    checks = [(rows, 9000, 9500), (rows[::-1], 9000, 9500),
              (doubled, 18000, 19000), (changed, 10000, 9500)]
    return [all(values == {"A": a, "B": b} for values in metrics(table, "SP-01")[0].values())
            for table, a, b in checks]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cli = argparse.ArgumentParser()
    cli.add_argument("--stdin", action="store_true")
    cli.add_argument("--reveal", action="store_true")
    args = cli.parse_args()
    if args.stdin:
        try:
            result = evaluate(json.loads(sys.stdin.buffer.read()), reveal=args.reveal)
        except (ValueError, RecursionError):
            result = {"status": "invalid", "error": "invalid JSON"}
        print(json.dumps(result))
        return
    for name in ("orders", "exams"):
        data = example(name)
        print(data["taskId"], data["candidate"], "->", data["target"])
        if name == "orders":
            print("旧例通过", sum(baseline_checks(data)), "/ 4")
        print("新增", data["edit"]["row"])
        result = evaluate(data, reveal=True)
        print("原表已有差异", result["beforeDifferent"], "新增后", result["status"])
        print("候选 / 目标（分数形式）", result["candidateValue"], result["targetValue"])
        print("排名反转", result["rankingReversed"], "蜕变检查", result["relation"])
        print("自动搜索示例", result["suggestedRow"], "切换目标规则重放", result["replay"]["status"])


if __name__ == "__main__":
    main()
