"""Estimate the count and time of the next call with only past onsets."""

import json
import pickle
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0150-when-does-the-partner-enter"))
from display import F
from timing import marked

with (F.OUT / "features.pkl").open("rb") as f:
    solo = [
        {
            "bird": r["bird"],
            "date": r["date"],
            "a": [a for a, b in r["spans"]],
            "name": None,
        }
        for r in pickle.load(f)
        if r["bird"] in F.PAIR and 2 <= len(r["spans"]) <= 5
    ]
necklace = {"02", "07", "08", "19", "22", "61"}
exchanges = [
    r | {"bird": "Necklace" if r["name"] in necklace else "Half Dome"}
    for r in marked()
    if r["match"] and r["quality"] == "clear" and r["group"] == "pair" and r["n"] >= 2
]


@lru_cache(None)
def fit(bird, date, k):
    train = [
        r["a"]
        for r in solo
        if r["bird"] == bird and r["date"] != date and len(r["a"]) >= k
    ]
    y = np.array([len(a) for a in train])
    counts, n = np.unique(y, return_counts=True)
    assert np.array_equal(counts, np.arange(k, 6))
    x = np.array([np.diff(a[:k]) for a in train])
    model = make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=500))
    model.fit(x, y)
    median = np.median([a[k] - a[k - 1] for a in train if len(a) > k])
    return model, n / n.sum(), median


def forecast(row, k):
    a = row["a"]
    model, prior, median = fit(row["bird"], row["date"], k)
    pred = model.predict_proba([np.diff(a[:k])])[0]
    true = len(a) - k
    last = a[k - 1] - a[k - 2]
    result = {
        "date": row["date"],
        "name": row["name"],
        "count": len(a),
        "bird": row["bird"],
        "gain": float(np.log2(pred[true] / prior[true])),
        "correct": int(np.argmax(pred) == true),
        "baseline": int(np.argmax(prior) == true),
        "dist": pred.tolist(),
        "prior": prior.tolist(),
    }
    if len(a) > k:
        actual = a[k] - a[k - 1]
        err = 10 * abs(actual - last)
        ref = 10 * abs(actual - median)
        result.update(
            error=err,
            ref=ref,
            within=int(err <= 100),
            ref_within=int(ref <= 100),
            difference=ref - err,
            predicted_onset=10 * (a[k - 1] + last),
            actual_onset=10 * a[k],
        )
    return result


def bootstrap(rows, key):
    days = sorted({r["date"] for r in rows})
    sums = np.zeros(len(days))
    counts = np.zeros(len(days))
    for r in rows:
        j = days.index(r["date"])
        sums[j] += r[key]
        counts[j] += 1
    weights = np.random.default_rng(152).multinomial(
        len(days), np.full(len(days), 1 / len(days)), size=5000
    )
    return [
        float(sums.sum() / counts.sum()),
        *np.quantile((weights @ sums) / (weights @ counts), [0.025, 0.975]).tolist(),
    ]


def summarize(rows):
    on = [r for r in rows if "error" in r]
    return {
        "n": len(rows),
        "dates": len({r["date"] for r in rows}),
        "correct": sum(r["correct"] for r in rows),
        "baseline": sum(r["baseline"] for r in rows),
        "bits": bootstrap(rows, "gain"),
        "continuing": len(on),
        "median_absolute_ms": float(np.median([r["error"] for r in on])),
        "mae_ms": float(np.mean([r["error"] for r in on])),
        "median_rule_ms": float(np.mean([r["ref"] for r in on])),
        "gain_ms": bootstrap(on, "difference"),
        "within_100": sum(r["within"] for r in on),
        "baseline_within_100": sum(r["ref_within"] for r in on),
    }


def main():
    global solo
    out = {}
    illustration = {}
    for tag, rows in [("solo", solo), ("exchange", exchanges)]:
        out[tag] = {}
        for k in [2, 3, 4]:
            scored = [
                forecast(r, k)
                for r in rows
                if len(r["a"]) >= k and ("b" not in r or r["b"] > r["a"][k - 1])
            ]
            out[tag][k] = summarize(scored)
            if tag == "exchange":
                illustration[k] = next(s for s in scored if s["name"] == "12")
            else:
                out[tag][k]["individual"] = {
                    bird: summarize([r for r in scored if r["bird"] == bird])
                    for bird in F.PAIR
                }
    out["example"] = illustration
    solo = [r for r in solo if max(np.diff(r["a"])) <= 150]
    fit.cache_clear()
    out["short_gaps"] = {
        k: summarize([forecast(r, k) for r in solo if len(r["a"]) >= k])
        for k in [2, 3, 4]
    }
    (HERE / "results.json").write_text(json.dumps(out, indent=2) + "\n")
    for typ in ["solo", "exchange"]:
        for k, r in out[typ].items():
            print(typ, k, {n: v for n, v in r.items() if n != "individual"})
    print(illustration)


if __name__ == "__main__":
    main()
