"""Frozen transfer scores, with opportunities for matched comparisons."""

from collections import defaultdict
from itertools import product

import numpy as np
from extra import additional, original
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
from voice import features

KEYS = [
    "spectrum",
    "lags",
    "pitch",
    "fundamental",
    "background",
    "noise",
    "old",
    "oldbg",
    "duration",
    "count",
]


def rule(train, test, feat, key):
    z = np.array([feat[r["id"]][key] for r in train + test])
    x = StandardScaler().fit(z[: len(train)]).transform(z)
    return (
        LogisticRegression(class_weight="balanced", C=0.1, max_iter=500)
        .fit(x[: len(train)], [int(r["sex"] == "female") for r in train])
        .decision_function(x[len(train) :])
    )


def matched(test, scores, fields):
    cells = defaultdict(lambda: [[], []])
    for i, r in enumerate(test):
        cells[tuple(len(r["spans"]) if k == "count" else r[k] for k in fields)][
            int(r["sex"] == "male")
        ].append(i)
    # Equal weight to bird pairs, then calendar-date pairs.
    pairs = defaultdict(lambda: defaultdict(list))
    s = np.stack(list(scores.values()), axis=1)
    for a, b in cells.values():
        for i, j in product(a, b):
            x, y = test[i], test[j]
            pairs[x["bird"], y["bird"]][x["date"], y["date"]].append(
                0.5 + 0.5 * np.sign(s[i] - s[j])
            )
    if not pairs:
        return {"pairs": 0}
    outcomes = np.array(
        [np.mean([np.mean(v, 0) for v in by.values()], 0) for by in pairs.values()]
    )
    return {
        "pairs": len(pairs),
        "dates": sum(map(len, pairs.values())),
        "n": sum(len(v) for by in pairs.values() for v in by.values()),
        "mean": dict(zip(scores, outcomes.mean(0).tolist())),
        "by_pair": {
            " / ".join(k): dict(zip(scores, v.tolist()))
            for k, v in zip(pairs, outcomes)
        },
    }


def evaluate(train, test, feat):
    scores = {k: rule(train, test, feat, k) for k in KEYS}
    y = np.array([int(r["sex"] == "female") for r in test])
    dates = np.unique([r["date"] for r in test])
    ix = np.searchsorted(dates, [r["date"] for r in test])
    w = np.random.default_rng(180).exponential(size=(5000, len(dates)))[:, ix]
    out = {
        "train": len(train),
        "test": len(test),
        "dates": len(dates),
        "counts": np.bincount(y).tolist(),
        "scores": {},
    }
    for k, p in scores.items():
        right = (p > 0) == y
        by_class = [int(right[y == c].sum()) for c in [0, 1]]
        acc = np.mean([np.mean(right[y == c]) for c in [0, 1]])
        boot = np.mean(
            [w[:, y == c] @ right[y == c] / w[:, y == c].sum(1) for c in [0, 1]], 0
        )
        out["scores"][k] = {
            "correct": by_class,
            "balanced": [float(acc), *np.quantile(boot, [0.025, 0.975]).tolist()],
            "auc": roc_auc_score(y, p),
        }
    for col in [
        ("date", "site", "device"),
        ("site", "device"),
        ("site", "device", "count"),
        ("date", "site", "device", "count"),
    ]:
        out["_".join(col)] = matched(test, scores, col)
    return out, scores


def series():
    extra, new = additional()
    first = features()
    return [r for r in original() if r["id"] in first], extra, first | new


def display(key, q):
    print(key, q["train"], q["counts"], q["dates"])
    for name in ["spectrum", "lags", "background", "old", "count"]:
        r = q["scores"][name]
        print(name, r["correct"], np.round(r["balanced"] + [r["auc"]], 3))
    for name in ["date_site_device", "site_device_count", "date_site_device_count"]:
        r = q[name]
        if r["pairs"]:
            print(
                name,
                r["pairs"],
                r["dates"],
                np.round(
                    [r["mean"][k] for k in ["spectrum", "background", "count"]], 3
                ),
            )
