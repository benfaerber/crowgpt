"""Disentangle the count convention, a known pair and same-sex verification."""

import json
import pickle
from collections import Counter, defaultdict

import numpy as np
from features import CATEGORIES, HERE, OUT, PAIR
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 139
MEASURES = [
    "combined",
    "count",
    "rhythm",
    "voice",
    "single",
    "bg",
    "meta",
    "category",
    "first",
    "width",
]


def dataset():
    with (OUT / "features.pkl").open("rb") as f:
        return [r for r in pickle.load(f) if "voice" in r]


def design(rows, key):
    if key == "meta":

        def categorical(k):
            return np.array(
                [[int(r[k] == u) for u in sorted({t[k] for t in rows})] for r in rows]
            )

        year = np.array([[int(r["date"][:4]), int(r["date"][5:7])] for r in rows])
        return np.column_stack([year, categorical("device"), categorical("site")])
    if key == "combined":
        return np.hstack([design(rows, "rhythm"), design(rows, "voice")])
    if key == "category":
        return np.array([[r["kind"] == c for c in CATEGORIES] for r in rows], float)
    if key == "first":
        return np.array([r["patches"][0] for r in rows])
    if key == "width":
        return np.array([[r["spans"][0][1] - r["spans"][0][0]] for r in rows])
    return np.array([r[key] for r in rows])


def model():
    return make_pipeline(
        StandardScaler(),
        LogisticRegression(C=0.05, class_weight="balanced", max_iter=1000),
    )


def predict(train, test, target, key):
    m = model()
    x = design(train + test, key)
    m.fit(x[: len(train)], [r[target] for r in train])
    return m.predict(x[len(train) :])


def performance(rows, target, pred, labels, block="date"):
    true = np.array([r[target] for r in rows])
    groups, inv = np.unique([r[block] for r in rows], return_inverse=True)
    c = confusion_matrix(true, pred, labels=labels)
    mask = true[:, None] == np.array(labels)
    correct = mask * (true == pred)[:, None]
    rng = np.random.default_rng(SEED)
    sims = []
    for _ in range(10):
        w = rng.exponential(size=(500, len(groups)))[:, inv]
        sims.extend(np.mean((w @ correct) / (w @ mask), axis=1))
    lo, hi = np.percentile(sims, [2.5, 97.5])
    return {
        "n": len(rows),
        "groups": len(groups),
        "correct": int(np.trace(c)),
        "balanced": np.mean(np.diag(c) / c.sum(1)),
        "lo": lo,
        "hi": hi,
        "matrix": c.tolist(),
    }


def panel(train, test, target, labels):
    ans = {}
    for key in MEASURES:
        if key == "category" and target == "kind":
            continue
        pred = predict(train, test, target, key)
        ans[key] = performance(test, target, pred, labels)
        if target == "kind":
            ans[key]["bird_ci"] = performance(test, target, pred, labels, "bird")
    return ans


def triplets(rows, ref):
    # Restrict to the most common shared park and one recorder model.
    park, device = Counter((r["site"], r["device"]) for r in rows).most_common(1)[0][0]
    groups = defaultdict(list)
    used = set()
    for r in rows:
        if (r["site"], r["device"]) != (park, device):
            continue
        key = (r["sex"], r["kind"])
        if (key, r["date"]) in used:
            continue
        groups[key].append(r)
        used.add((key, r["date"]))
    keys = ["voice", "single", "bg", "rhythm"]
    ready = []
    for group in groups.values():
        names = np.array([r["bird"] for r in group])
        if len(set(names)) < 2 or len(set(names)) == len(names):
            continue
        distances = []
        for k in keys:
            x = StandardScaler().fit(design(ref, k)).transform(design(group, k))
            distances.append(np.linalg.norm(x[:, None] - x[None, :], axis=2))
        d = np.stack(distances, axis=2)
        wins = 0.5 + 0.5 * np.sign(d[:, None, :, :] - d[:, :, None, :])
        ready.append((group, names, wins))

    def stat(rng=None):
        arr = []
        identities = []
        n = 0
        for group, names, wins in ready:
            if rng is not None:
                names = rng.permutation(names)
            same = names[:, None] == names
            mask = (same & ~np.eye(len(names), dtype=bool))[:, :, None] & ~same[
                :, None, :
            ]
            count = mask.sum(axis=(1, 2))
            ok = count > 0
            n += int(count.sum())
            s = (wins * mask[:, :, :, None]).sum((1, 2))[ok] / count[ok, None]
            arr.extend(s)
            identities.extend(names[ok])
        return np.mean(arr, axis=0), np.array(arr), identities, n

    score, arr, birds, n = stat()
    rng = np.random.default_rng(SEED)
    perm = np.array([stat(rng)[0] for _ in range(5000)])
    out = {
        "triplets": n,
        "queries": len(arr),
        "birds": len(set(birds)),
        "strata": len(ready),
    }
    for i, k in enumerate(keys):
        per = [arr[np.array(birds) == b, i].mean() for b in sorted(set(birds))]
        out[k] = {
            "mean": score[i],
            "bird_mean": np.mean(per),
            "by_bird": per,
            "permutation_p": float((1 + (perm[:, i] >= score[i] - 1e-10).sum()) / 5001),
        }
    return out


def main():
    rows = dataset()
    pair = [r for r in rows if r["bird"] in PAIR]
    others = [r for r in rows if r["bird"] not in PAIR]
    nov = [r for r in others if r["date"] not in {q["date"] for q in pair}]
    rev = [r for r in pair if r["date"] not in {q["date"] for q in others}]
    early = [r for r in pair if r["date"] < "2026"]
    late = [r for r in pair if r["date"] >= "2026"]
    result = {
        "categories": CATEGORIES,
        "pair": PAIR,
        "unique": len(rows),
        "birds": len({r["bird"] for r in rows}),
        "dates": len({r["date"] for r in rows}),
        "pair_train": len(early),
        "transfer_train": len(pair),
        "transfer_birds": len({r["bird"] for r in nov}),
    }
    result["transfer"] = panel(pair, nov, "kind", CATEGORIES)
    result["reverse"] = panel(others, rev, "kind", CATEGORIES)
    result["identification"] = panel(early, late, "bird", PAIR)
    pred = np.empty(len(late), object)
    for kind in CATEGORIES:
        idx = [i for i, r in enumerate(late) if r["kind"] == kind]
        pred[idx] = predict(
            [r for r in early if r["kind"] != kind],
            [late[i] for i in idx],
            "bird",
            "voice",
        )
    result["cross_category"] = performance(late, "bird", pred, PAIR)
    result["counts"] = {
        c: dict(Counter(len(r["spans"]) for r in rows if r["kind"] == c))
        for c in CATEGORIES
    }
    result["matched"] = triplets(others, pair)
    result["verified"] = sum(r["verified"] for r in late)
    result["sex_transfer"] = performance(
        nov, "sex", predict(pair, nov, "sex", "voice"), ["female", "male"]
    )
    (HERE / "results.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    for key in ("transfer", "reverse", "identification"):
        print(key, [(k, round(v["balanced"], 3)) for k, v in result[key].items()])
    for key in ("counts", "matched", "cross_category", "sex_transfer"):
        print(key, result[key])
