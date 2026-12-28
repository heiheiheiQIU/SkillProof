"""Exhaustive comparison on single-student histories, up to two edits."""
from itertools import product
from adaptive import search
from stat_rules import LAST_SCORE, MEAN_SCORE


def hit(key, scores):
    if max(scores) < 60:
        return False
    if key == LAST_SCORE:
        return scores[-1] < 60
    return sum(scores) < 60 * len(scores)


def exhaustive(key, history, pool):
    probes = 0
    for size in (1, 2):
        best = None
        for suffix in product(pool, repeat=size):
            probes += 1
            if hit(key, history + suffix):
                cost = max(abs(v - 60) for v in suffix)
                if best is None or cost < best:
                    best = cost
        if best is not None:
            return (size, best), probes
    raise AssertionError(history)


def run(key):
    n = single = better = fixed_cost = cost = fixed_checks = full_checks = checks = 0
    for history in product((0, 40, 59, 60, 61, 70, 89, 90, 99, 100), repeat=2):
        if hit(key, history):
            continue
        rows = [["A", x] for x in history]
        result = search(key, rows)
        suffix = tuple(r[1] for r in result["edits"])
        assert hit(key, history + suffix)
        optimum, probes = exhaustive(key, history, range(101))
        fixed, limited = exhaustive(key, history, (0, 59, 60, 100))
        assert optimum == (len(suffix), max(abs(v-60) for v in suffix))
        assert fixed[0] == optimum[0]
        n += 1
        single += optimum[0] == 1
        better += optimum[1] < fixed[1]
        cost += optimum[1]
        fixed_cost += fixed[1]
        full_checks += probes
        fixed_checks += limited
        checks += 1 + int(result["control"] is not None)
    return n, single, better, round(fixed_cost/n, 2), round(cost/n, 2), fixed_checks, full_checks, checks


if __name__ == "__main__":
    print("rule tables single improved fixedDistance adaptiveDistance fixedChecks fullChecks adaptiveChecks")
    for rule in (MEAN_SCORE, LAST_SCORE):
        print(rule, *run(rule))
