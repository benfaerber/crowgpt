"""Early acceleration and continuation, avoiding the use of the final interval."""

import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0173-shared-tempo"))
from rhythm import aggregate, all_files, intervals, pulses, runs, save, weights


def inputs(rows, k, clock="a"):
    v = np.array([intervals(t, clock)[: k - 1] for r, t in rows])
    return np.column_stack([v.mean(1), v[:, -1] - v[:, 0], v.std(1)]) / 100


def score(train, rows, k, lead, clock="a"):
    if not rows:
        return {}

    def target(sample):
        return np.array([int(x["n"] > k + lead) for f, x in sample])

    x = inputs(train, k)
    z = inputs(rows, k, clock)
    y = target(rows)
    w = weights(train)
    p = []
    for j in (1, 2, 3):
        clf = LogisticRegression(C=1.0).fit(
            x[:, :j], target(train), sample_weight=w * len({r["who"] for r, x in train})
        )
        p.append(clf.predict_proba(z[:, :j])[:, 1])
    loss = [-np.log2(np.where(y, t, 1 - t)) for t in p]
    out = aggregate(
        rows,
        {
            "prevalence": y,
            "base": loss[0],
            "drift": loss[1],
            "gain": loss[0] - loss[1],
            "rough_gain": loss[1] - loss[2],
        },
    )
    cells = defaultdict(list)
    for i, (r, t) in enumerate(rows):
        cells[r["rid"]].append(i)
    for tag, idx in [("all", None), ("mean", 0), ("first", 1)]:
        a = []
        v = []
        for cell in cells.values():
            for i, j in combinations(cell, 2):
                if y[i] == y[j]:
                    continue
                if y[i] == 0:
                    i, j = j, i
                if idx == 0 and abs(z[i, 0] - z[j, 0]) > 0.5:
                    continue
                if (
                    idx == 1
                    and abs(np.diff(rows[i][1]["a"])[0] - np.diff(rows[j][1]["a"])[0])
                    > 5
                ):
                    continue
                a.append(rows[i])
                v.append((z[j, 1] - z[i, 1]) * 100)
        if a:
            out[tag] = aggregate(
                a, {"short_minus_long": v, "correct": 0.5 + 0.5 * np.sign(v)}
            )
    return out


if __name__ == "__main__":
    data = all_files()
    data["pulse_test"] = list(pulses("test"))
    out = {}
    for k, l in [(4, 1), (4, 0), (5, 1), (3, 1)]:
        train = runs(data["train"], k + l)
        for group in ["test", "raven", "beyond", "pulse_test", "recovered"]:
            for check in (
                ["main", "mid", "clean"] if group == "test" and k == 4 else ["main"]
            ):
                rows = runs(data[group], k + l, clean=check == "clean", people=5)
                d = score(train, rows, k, l, "mid" if check == "mid" else "a")
                key = f"{group}_{k}_{l}_{check}"
                out[key] = d
                if group == "test" or k == 4 and l == 1:
                    print(
                        key,
                        len(rows),
                        np.round(d["estimates"]["gain"], 4),
                        np.round(
                            d.get("mean", {}).get("estimates", {}).get("correct", [0]),
                            3,
                        ),
                    )
    save(HERE / "results.json", out)
