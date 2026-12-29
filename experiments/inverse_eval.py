"""Compare full pass-vector sets with all 101 + 101^2 legal score tuples."""
from itertools import product
from inverse import representatives
from hypotheses import generate


def signature(scores, specs):
    v = sorted(scores)
    n = len(v)
    twice = v[n//2] + v[(n-1)//2]
    return tuple({"min": v[0]>=t, "max": v[-1]>=t, "first": scores[0]>=t,
                  "last": scores[-1]>=t, "mean": sum(v)>=n*t,
                  "median": twice>=2*t}[op] for op, t in specs)


def run():
    full = kept = 0
    for history in [(0,), (80,), (59,60), (99,1), (98,30,50), (0,100,0,100)]:
        for op, t in [("mean",60), ("median",70), ("max",90), ("last",1), ("min",99)]:
            specs = generate(f'df.groupby("studentId")["score"].{op}().ge({t}).mean()')
            for k in (1, 2):
                expected = {signature(history + x, specs) for x in product(range(101), repeat=k)}
                edits = list(representatives(history, specs, k))
                actual = {signature(history + x, specs) for x in edits}
                assert actual == expected and len(actual) == len(edits)
                full += 101**k
                kept += len(edits)
    print("exhaustive", full, "representatives", kept)


if __name__ == "__main__":
    run()
