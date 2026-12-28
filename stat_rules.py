"""Candidate-only extensions for the two confirmed targets."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from typing import Callable


@dataclass(frozen=True)
class Rule:
    task: str
    aggregation: str
    correction: str
    unit: str
    explanation: str
    reduce: Callable


MAX_ORDER = "mean_max_order"
MEAN_SCORE = "pass_by_mean"
LAST_SCORE = "pass_by_last"
RULES = {
    MAX_ORDER: Rule("SP-01", "max", "sum", "每位买家的最大订单",
                    "只保留最大一笔会漏掉同一买家的其他消费。", max),
    MEAN_SCORE: Rule("SP-02", "mean", "max", "学生平均成绩",
                     "平均分可能低于 60，即使学生曾经及格。", lambda x: Fraction(sum(x), len(x))),
    LAST_SCORE: Rule("SP-02", "last", "max", "学生末次成绩",
                     "按输入顺序只保留末次成绩，可能覆盖之前的及格记录。", lambda x: x[-1]),
}


def compute(rule, rows):
    groups = defaultdict(list)
    if rule.task == "SP-01":
        for _, channel, buyer, amount in rows:
            groups[channel, buyer].append(amount)
        result = {}
        for channel in ("A", "B"):
            amounts = [rule.reduce(v) for (c, _), v in groups.items() if c == channel]
            result[channel] = Fraction(sum(amounts), len(amounts))
        return result
    for student, score in rows:
        groups[student].append(score)
    return Fraction(sum(rule.reduce(v) >= 60 for v in groups.values()), len(groups))
