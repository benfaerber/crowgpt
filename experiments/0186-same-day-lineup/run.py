"""Two same-sex candidates sharing recording conditions."""

import sys
from collections import defaultdict
from datetime import date
from itertools import combinations, product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0180-unseen-named-calls"))
sys.path.insert(0, str(HERE.parent / "0178-tempo-and-identity"))
from identity import F, save
from validation import rule, series

KEYS = ["spectrum", "old", "background", "count"]


def days(x, y):
    return abs((date.fromisoformat(x) - date.fromisoformat(y)).days)


def evaluate(rows, feat, window, limit):
    cells = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for r in rows:
        cells[r["site"], r["device"], r["sex"]][r["bird"]][r["date"]].append(r)
    out = defaultdict(lambda: defaultdict(list))
    for cell in cells.values():
        for a, b in combinations(sorted(cell), 2):
            for da, db in product(cell[a], cell[b]):
                if days(da, db) > window:
                    continue
                train = []
                for name in (a, b):
                    # Encode candidate A as positive for the binary scoring function.
                    train.extend(
                        r | {"sex": "female" if name == a else "male"}
                        for d, g in cell[name].items()
                        if d not in (da, db) and max(days(d, da), days(d, db)) <= limit
                        for r in g
                    )
                if (
                    min(
                        len({r["date"] for r in train if r["bird"] == name})
                        for name in (a, b)
                    )
                    < 2
                ):
                    continue
                x, y = cell[a][da], cell[b][db]
                z = np.stack([rule(train, x + y, feat, k) for k in KEYS], axis=1)
                key = tuple(sorted((da, db)))
                out["all"][key].append(
                    0.5 + 0.5 * np.sign(z[: len(x)].mean(0) - z[len(x) :].mean(0))
                )
                scores = [
                    0.5 + 0.5 * np.sign(z[i] - z[len(x) + j])
                    for i, r in enumerate(x)
                    for j, t in enumerate(y)
                    if len(r["spans"]) == len(t["spans"])
                ]
                if scores:
                    out["count"][key].append(np.mean(scores, 0))
    return {
        k: {
            "date_pairs": len(g),
            "comparisons": sum(map(len, g.values())),
            "accuracy": dict(
                zip(KEYS, np.mean([np.mean(v, 0) for v in g.values()], 0))
            ),
        }
        for k, g in out.items()
    }


if __name__ == "__main__":
    a, b, f = series()
    rows = [r for r in a + b if r["bird"] not in F.PAIR]
    report = {
        f"gap{w}_limit{l}": evaluate(rows, f, w, l)
        for w, l in [(0, 9999), (0, 365), (14, 9999), (14, 365)]
    }
    save(HERE / "results.json", report)
    print(report)
