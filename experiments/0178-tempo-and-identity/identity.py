"""One named bird per date and matched reference comparisons."""

import json
import pickle
import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0139-named-crows"))
import features as F

DATA = F.DATA / "experiments"


def original():
    return pickle.loads((F.OUT / "features.pkl").read_bytes())


def rhythm(r):
    a, b = np.array(r["spans"]).T
    d = np.diff(a) * 10
    if not 2 <= len(a) <= 5 or max(d) > 1500:
        return None
    return {
        "tempo": [d.mean()],
        "shape": d / d.mean(),
        "duration": [(b - a).mean() * 10],
        "clock": [d.mean(), d[0], d[-1], d.std()],
        "joint": [d.mean(), (b - a).mean() * 10],
    }


def queries(rows, restrict=True, same_count=True):
    groups = defaultdict(dict)
    for r in sorted(rows, key=lambda r: r["id"]):
        if restrict and r["bird"] in F.PAIR:
            continue
        k = (r["site"], r["device"], r["sex"], len(r["spans"]) if same_count else None)
        groups[k].setdefault((r["bird"], r["date"]), r)
    for cell in groups.values():
        items = list(cell.values())
        for x in items:
            a = [r for r in items if r["date"] != x["date"] and r["bird"] == x["bird"]]
            b = [r for r in items if r["date"] != x["date"] and r["bird"] != x["bird"]]
            for u, v in product(a, b):
                if u["date"] != v["date"]:
                    yield x, u, v


def match(rows, features, scales, day_limit=None, restrict=True):
    triples = list(queries(rows, restrict))
    by = defaultdict(lambda: defaultdict(list))
    for x, a, b in triples:
        if day_limit is not None:
            da, db = [
                abs(
                    int(
                        (np.datetime64(r["date"]) - np.datetime64(x["date"]))
                        / np.timedelta64(1, "D")
                    )
                )
                for r in [a, b]
            ]
            if abs(da - db) > day_limit:
                continue

        def dist(s, x=x):
            return np.array(
                [
                    np.mean(
                        (
                            (np.array(features[x["id"]][k]) - features[s["id"]][k])
                            / scale
                        )
                        ** 2
                    )
                    for k, scale in scales.items()
                ]
            )

        by[x["bird"]][x["id"]].append(0.5 + 0.5 * np.sign(dist(b) - dist(a)))
    if not by:
        return {}
    v = np.stack(
        [np.mean([np.mean(c, 0) for c in group.values()], 0) for group in by.values()]
    )
    boot = np.random.default_rng(178).choice(len(v), (5000, len(v)))
    low, high = np.quantile(v[boot].mean(1), [0.025, 0.975], axis=0)
    return {
        "birds": len(by),
        "queries": sum(len(g) for g in by.values()),
        "comparisons": sum(len(z) for g in by.values() for z in g.values()),
        "results": {k: [m, a, b] for k, m, a, b in zip(scales, v.mean(0), low, high)},
        "by_bird": {q: dict(zip(scales, m.tolist())) for q, m in zip(by, v)},
    }


def before(r):
    return r["date"] < "2026-01-01"


def pair(rows):
    return [r for r in rows if r["bird"] in F.PAIR]


def classify(train, test, features, sets):
    y = np.array([int(r["bird"] == F.PAIR[0]) for r in train])
    truth = np.array([int(r["bird"] == F.PAIR[0]) for r in test])
    dates = np.unique([r["date"] for r in test])
    ids = np.searchsorted(dates, [r["date"] for r in test])
    w = np.random.default_rng(178).exponential(size=(5000, len(dates)))[:, ids]
    out = {}
    preds = {}
    for name, keys in sets.items():
        matrix = np.stack(
            [
                np.concatenate([np.atleast_1d(features[r["id"]][k]) for k in keys])
                for r in train + test
            ]
        )
        x = StandardScaler().fit(matrix[: len(train)]).transform(matrix)
        model = LogisticRegression(class_weight="balanced", C=0.1, max_iter=500).fit(
            x[: len(y)], y
        )
        t = model.decision_function(x[len(y) :])
        preds[name] = t
        correct = (t > 0) == truth
        per = [correct[truth == k].mean() for k in [0, 1]]
        boot = np.mean(
            [
                w[:, truth == k] @ correct[truth == k] / w[:, truth == k].sum(1)
                for k in [0, 1]
            ],
            0,
        )
        out[name] = {
            "accuracy": [np.mean(per), *np.quantile(boot, [0.025, 0.975]).tolist()],
            "correct": [int(correct[truth == k].sum()) for k in [0, 1]],
        }
    return {
        "train": len(train),
        "test": len(test),
        "dates": len(dates),
        "counts": np.bincount(truth).tolist(),
        "scores": out,
    }, preds


def save(path, out):
    path.write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
