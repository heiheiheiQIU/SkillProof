"""Frozen generator, intentionally imports no project code."""
import json
from random import Random


def cases():
    rng = Random(271828)
    for t in (47, 67, 83):
        for n in (3, 7, 12):
            for kind in ("single", "extreme", "near", "uneven"):
                rows = []
                for i in range(n):
                    count = {"single": 1, "extreme": 3, "near": 4, "uneven": 6 if i==0 else 1}[kind]
                    for _ in range(count):
                        if kind == "extreme":
                            score = rng.choice([0, 100])
                        elif kind == "near":
                            score = rng.randint(t-2, t+2)
                        else:
                            score = rng.randint(0, 100)
                        rows.append([f"s{i:02}", score])
                yield dict(id=f"{t}-{n}-{kind}", threshold=t, kind=kind, rows=rows)


def render():
    return "".join(json.dumps(c, separators=(",", ":")) + "\n" for c in cases())


if __name__ == "__main__":
    print(render(), end="")
