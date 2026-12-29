"""Generate single-site neighbors of an SP-02 aggregation expression."""
import ast
from collections import defaultdict
from fractions import Fraction
from statistics import median

from diagnosis import Planner
from inverse import generator

OPS = {"max": max, "min": min, "mean": lambda v: Fraction(sum(v), len(v)),
       "median": median, "last": lambda v: v[-1], "first": lambda v: v[0]}


def generate(source):
    if not isinstance(source, str) or len(source) > 2048:
        raise ValueError("invalid source")
    try:
        tree = ast.parse(source.strip(), mode="eval")
        comparison = tree.body.func.value
        op = comparison.func.value.func.attr
        threshold = comparison.args[0].value
        if op not in OPS or type(threshold) is not int or not 1 <= threshold <= 99:
            raise ValueError("unsupported aggregation or threshold")
        template = f'df.groupby("studentId")["score"].{op}().ge({threshold}).mean()'
        if ast.dump(tree) != ast.dump(ast.parse(template, mode="eval")):
            raise ValueError("unsupported expression")
    except (SyntaxError, AttributeError, IndexError, RecursionError) as exc:
        raise ValueError("unsupported expression") from exc
    return [(op, threshold)] + [(other, threshold) for other in OPS if other != op] + [
        (op, threshold-1), (op, threshold+1)]


def build(source, rows, strategy="expanded", *, allow_new=False):
    specs = generate(source)
    def predict(table):
        groups = defaultdict(list)
        for key, score in table:
            groups[key].append(score)
        return tuple(Fraction(sum(OPS[op](v) >= t for v in groups.values()), len(groups))
                     for op, t in specs)

    pool = {0, 59, 60, 100}
    if strategy not in ("fixed", "expanded", "uniform", "inverse"):
        raise ValueError("unknown pool")
    if strategy in ("expanded", "uniform"):
        for _, threshold in specs:
            pool.update((max(0, threshold-1), threshold))
    if strategy == "uniform":
        # Retain the four baseline scores; spread extra points across the range.
        count = len(pool)
        pool = {0, 59, 60, 100}
        while len(pool) < count:
            pool.add(max(range(101), key=lambda x: min(abs(x-y) for y in pool)))
    return Planner(rows, depth=2, labels=[f"{op}>={t}" for op, t in specs],
                   predict=predict, pool=sorted(pool),
                   new_scores=sorted({0, *(t for _, t in specs)}) if allow_new else (),
                   generate_scores=generator(rows, specs) if strategy == "inverse" else None)


if __name__ == "__main__":
    import argparse
    import json
    from demo import example
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("observed", type=Fraction)
    parser.add_argument("answers", nargs="*", type=Fraction)
    parser.add_argument("--budget", type=int)
    parser.add_argument("--inverse", action="store_true")
    parser.add_argument("--allow-new", action="store_true")
    parser.add_argument("--unique-first", action="store_true")
    args = parser.parse_args()
    if args.unique_first and args.budget is None:
        parser.error("--unique-first requires --budget")
    plan = build(args.source, example("exams")["before"],
                 "inverse" if args.inverse else "expanded", allow_new=args.allow_new)
    if args.budget is not None:
        from budget import Budget
        plan = Budget(plan, args.budget, unique_first=args.unique_first)
    print(json.dumps(plan.next_test(args.observed, args.answers), indent=2))
