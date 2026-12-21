"""Forecast the count from prefixes, then compare unequal counts in a shared setting."""

import json
import pickle
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "0138-caw-endings"))
from endings import aggregate, summary
from measure import HERE, OUT


def data():
    with (OUT / "sequences.pkl").open("rb") as f:
        rows = pickle.load(f)
    groups = defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r)
    for g in ["test", "recovered"]:
        assert not {r["who"] for r in groups[g]} & {r["who"] for r in groups["train"]}
    return groups


def holm(p):
    out = {}
    adj = 0
    for i, (k, v) in enumerate(sorted(p.items(), key=lambda kv: kv[1])):
        adj = max(adj, min(1.0, (len(p) - i) * v))
        out[k] = adj
    return out


def weights(rows):
    names = [r["who"] for r in rows]
    c = Counter(names)
    return np.array([1 / c[k] for k in names])


def compare(rows, counts, scores, details=False):
    cells = defaultdict(list)
    subjects = defaultdict(list)
    total = 0
    for i, r in enumerate(rows):
        cells[r["rid"]].append(i)
    for indices in cells.values():
        wins = [
            0.5
            + 0.5 * np.sign((scores[i] - scores[j]) * (int(counts[i]) - int(counts[j])))
            for i, j in combinations(indices, 2)
            if counts[i] != counts[j]
        ]
        if wins:
            subjects[rows[indices[0]]["who"]].append(float(np.mean(wins)))
            total += len(wins)
    if not subjects:
        return {}
    means = np.array([np.mean(v) for v in subjects.values()])
    out = dict(
        pairs=total, groups=sum(map(len, subjects.values())), **summary(means, 0.5)
    )
    if details:
        out["by_bird"] = {
            k: {"groups": len(v), "rate": np.mean(v)} for k, v in subjects.items()
        }
        rest = [
            np.mean(v)
            for k, v in subjects.items()
            if k not in ("Half Dome", "Necklace")
        ]
        out["other_birds"] = float(np.mean(rest)) if rest else None
    return out


def design(rows, k, view):
    if view in ["early", "bg"]:
        # Retain relative envelope and timbre, discard absolute level and constant length.
        return np.array([r[view][2:] for r in rows])
    intervals = np.array([np.diff(r["spans"][:k, 0]) for r in rows])
    if view == "pace":
        return intervals
    if view == "slow":
        return -intervals[:, :1]
    f = np.array([r["full"][:k] for r in rows])
    x = f[:, :, 1:].reshape(len(rows), -1)
    if view == "shape":
        return x
    if view == "level":
        return f[:, :, 0]
    if view == "duration":
        return f[:, :, 1:3].reshape(len(rows), -1)
    if view == "shape_pace":
        return np.column_stack([x, intervals])
    raise KeyError(view)


def forecast(train, test, k, view, binary=False):
    def target(group):
        counts = np.array([r["n"] for r in group])
        return (counts >= k + 2).astype(int) if binary else np.minimum(counts, 6) - 2

    y = target(train)
    truth = target(test)
    w, v = weights(train), weights(test)
    baseline = np.bincount(y, weights=w) / sum(w)
    scale = StandardScaler()
    X = scale.fit_transform(design(train, k, view), sample_weight=w)
    model = LogisticRegression(C=0.1, max_iter=1500).fit(X, y, sample_weight=w)
    pred = model.predict_proba(scale.transform(design(test, k, view)))
    expected = pred @ model.classes_
    observed = pred[np.arange(len(test)), truth]
    gain = np.log2(np.maximum(observed, 1e-12) / baseline[truth])
    brief = {
        "top_accuracy": np.average(pred.argmax(1) == truth, weights=v),
        "baseline_accuracy": np.average(truth == baseline.argmax(), weights=v),
        "balanced": np.mean(
            [
                np.average(pred[truth == t].argmax(1) == t, weights=v[truth == t])
                for t in np.unique(truth)
            ]
        ),
        "bits": np.average(gain, weights=v),
    }
    if binary:
        brief["auc"] = roc_auc_score(truth, expected, sample_weight=v)
    return brief, gain, expected, truth


def test_task(train, test, k, cut, views, exact=False):
    binary = k > 1

    def include(r):
        return r["n"] >= cut and (not exact or r["n"] <= 5)

    train = [r for r in train if include(r)]
    test = [r for r in test if include(r)]
    names = [r["who"] for r in test]
    named = test[0]["group"] == "named"
    result = {
        "train": len(train),
        "rows": len(test),
        "people": len(set(names)),
        "counts": dict(Counter(r["n"] for r in test)),
    }
    diffs = {}
    for view in views:
        if view == "bg" and any(r["bg"] is None for r in test):
            continue
        brief, gain, expected, truth = forecast(train, test, k, view, binary)
        diffs[view] = gain
        if view in ["shape", "early", "shape_pace", "pace", "bg"]:
            brief["effect"] = summary(aggregate(names, gain))
            brief["paired"] = compare(test, truth, expected, named)
        if named and not binary:
            brief["accuracy_by_bird_weighted"] = brief["top_accuracy"]
        result[view] = brief
    if binary:
        result["increment_over_pace"] = summary(
            aggregate(names, diffs["shape_pace"] - diffs["pace"])
        )
        result["first_interval"] = compare(
            test, truth, design(test, k, "slow")[:, 0], named
        )
    else:
        result["first_interval"] = compare(
            test, truth, design(test, 2, "slow")[:, 0], named
        )
    return result


def main():
    g = data()
    train = g.pop("train")
    g["clean"] = [r for r in g["test"] if r["clean"]]
    results = {}
    for key, test in g.items():
        print(key, len(test), flush=True)
        single = ["early", "shape", "duration", "level", "bg"]
        multi = ["shape_pace", "pace", "shape", "level", "duration", "bg"]
        obj = {
            "count": test_task(train, test, 1, 2, single),
            "two": test_task(train, test, 2, 3, multi),
            "three": test_task(train, test, 3, 4, multi),
        }
        if key == "test":
            obj["exact"] = test_task(train, test, 1, 2, single, True)
            obj["two_inclusive"] = test_task(train, test, 2, 2, multi)
            obj["three_inclusive"] = test_task(train, test, 3, 3, multi)
            tests = {
                "early": obj["count"]["early"]["effect"]["p"],
                "first": obj["count"]["shape"]["effect"]["p"],
                "two": obj["two"]["shape_pace"]["effect"]["p"],
                "three": obj["three"]["shape_pace"]["effect"]["p"],
            }
            obj["holm"] = holm(tests)
        results[key] = obj
    (HERE / "results.json").write_text(
        json.dumps(results, indent=2, allow_nan=False) + "\n"
    )
