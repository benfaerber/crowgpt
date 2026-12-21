"""Fixed-deadline timing forecasts. Compare the same decisions with and without the decay profile."""

import json
import sys
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0166-forecast-at-the-fade"))
from extract import LANDMARKS, load, scan
from model import assess, weights


def loss(y, p):
    return -np.log2(np.where(y, p, 1 - p))


def forecast(rows, j):
    w = weights(rows)
    z = np.array(
        [
            [
                r["history"],
                r["prior"],
                r["interval"],
                r["first"],
                r["snr"],
                r["rise"],
                *r["features"][j],
            ]
            for r in rows
        ]
    )
    tags = np.array([r["pop"] for r in rows])
    train = tags == "train"
    deadline = LANDMARKS[j] * 10 + 52

    def label(k):
        t = np.array([r[k] if r[k] is not None else -1 for r in rows])
        return t, (t >= deadline + 100) & (t <= deadline + 350)

    t, y = label("target")
    other, alt = label("other")
    pred = []
    for size in [6, 10]:
        clf = HistGradientBoostingClassifier(
            max_iter=80,
            learning_rate=0.07,
            max_leaf_nodes=9,
            min_samples_leaf=60,
            l2_regularization=2,
            early_stopping=False,
            random_state=167,
        )
        clf.fit(z[train, :size], y[train], sample_weight=w[train] / w[train].mean())
        pred.append(clf.predict_proba(z[:, :size])[:, 1])
    a, b = pred
    out = {}
    strong = np.array([r["strong"] for r in rows])
    for name, mask, v in [
        ("test", tags == "test", y),
        ("raven", tags == "raven", y),
        ("strong", (tags == "test") & strong, y),
        ("other", (tags == "test") & (other >= 0), alt),
        ("still", (tags == "test") & (t > deadline), y),
        ("continues", (tags == "test") & (t > deadline) & (t <= 1100), y),
    ]:
        sub = [rows[i] for i in np.flatnonzero(mask)]
        w2 = weights(sub)
        baseline, full = loss(v[mask], a[mask]), loss(v[mask], b[mask])
        s = assess(sub, np.column_stack([v[mask], baseline, full, baseline - full]))
        s["auc"] = [roc_auc_score(v[mask], p[mask], sample_weight=w2) for p in pred]
        s["bins"] = []
        for lo, hi in [(-1, 3), (3, 9), (9, 15), (15, 1000)]:
            ix = (z[mask, 6] >= lo) & (z[mask, 6] < hi)
            if ix.any():
                s["bins"].append(
                    [int(ix.sum()), float(np.average(v[mask][ix], weights=w2[ix]))]
                )
        out[name] = s
    return out


if __name__ == "__main__":
    data = load()
    res = {}
    with scan.Run("0167 next 250 ms", ["fit"]).stage("fit") as stage:
        for i in [0, 1]:
            for j in range(3):
                g = forecast([r for r in data if r["second"] == bool(i)], j)
                key = f"{i + 1}_{LANDMARKS[j] * 10 + 52}"
                res[key] = g
                for name, q in g.items():
                    if name == "test" or j == 1:
                        print(
                            key,
                            name,
                            q["pairs"],
                            np.round(q["means"][:3] + q["delta"] + q["auc"], 4),
                        )
                stage.update(3 * i + j + 1, 6)
    (HERE / "results.json").write_text(
        json.dumps(res, indent=2, allow_nan=False) + "\n"
    )
