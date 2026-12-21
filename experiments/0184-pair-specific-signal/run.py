"""Compare pair-specific and other-bird scores against the same date-held-out targets."""

import sys
from pathlib import Path

import numpy as np
from scipy.signal import correlate, resample_poly
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0180-unseen-named-calls"))
from extra import candidates
from identity import F, pair, save
from validation import matched, rule, series


def wave(r):
    y = resample_poly(F.load(r), 1, 4)
    return np.diff(y.astype(float))


def audit(rows, test):
    src = {r["id"]: r for r in list(F.solo()) + list(candidates())}
    block = 1200
    q = []
    for r in test:
        y = wave(src[r["id"]])
        center = int(np.argmax(np.convolve(y * y, np.ones(block), mode="valid")))
        crop = y[center : center + block]
        q.append(crop / np.linalg.norm(crop))
    maxima = np.zeros((len(rows), len(test)))
    with F.Run("0184 waveform overlap", ["compare"]).stage("compare") as stage:
        for i, r in enumerate(rows):
            y = wave(src[r["id"]])
            if len(y) < block:
                continue
            sums = np.r_[0, np.cumsum(y * y)]
            den = np.sqrt(np.maximum(sums[block:] - sums[:-block], 1e-12))
            for j, z in enumerate(q):
                if r["id"] != test[j]["id"]:
                    maxima[i, j] = (
                        abs(correlate(y, z, "valid", method="fft")) / den
                    ).max()
            if i % 20 == 0 or i == len(rows) - 1:
                stage.update(i + 1, len(rows))
    return maxima


def stats(y, p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return {
        "auc": roc_auc_score(y, p),
        "balanced": float(np.mean([((p[y == v] >= 0.5) == v).mean() for v in [0, 1]])),
        "logloss": float(np.mean(-np.log2(np.where(y, p, 1 - p)))),
    }


def metadata(rows):
    return DictVectorizer(sparse=False).fit_transform(
        [
            {
                "year": r["date"][:4],
                "month": r["date"][5:7],
                "device": r["device"],
                "site": r["site"],
            }
            for r in rows
        ]
    )


def main():
    first, extra, feat = series()
    test = pair(extra)
    days = {r["date"] for r in test}
    train = [r for r in pair(first) if r["date"] not in days]
    other = [
        r for r in first + extra if r["bird"] not in F.PAIR and r["date"] not in days
    ]
    ranks = audit(train + test, test)
    out = {
        "training": len(train),
        "other": len(other),
        "test": len(test),
        "max_cross": float(ranks[: len(train)].max()),
        "max_within": float(ranks[len(train) :].max()),
        "over_08": int(sum(ranks.max(0) >= 0.8)),
    }
    print(out)
    assert out["over_08"] == 0, "Remove likely duplicates before reporting performance"
    for r in other:
        assert r["date"] not in days
    allrows = train + test
    n = len(train)
    p = np.zeros(len(allrows))
    for tr, va in GroupKFold(5).split(train, groups=[r["date"] for r in train]):
        p[va] = rule([train[i] for i in tr], [train[i] for i in va], feat, "spectrum")
    p[n:] = rule(train, test, feat, "spectrum")
    s = rule(other, allrows, feat, "spectrum")
    vec = metadata(allrows)
    y = np.array([int(r["sex"] == "female") for r in allrows])
    dates = np.unique([r["date"] for r in test])
    w = np.random.default_rng(184).exponential(size=(5000, len(dates)))[
        :, np.searchsorted(dates, [r["date"] for r in test])
    ]
    pred = {"pair": 1 / (1 + np.exp(-p[n:])), "general": 1 / (1 + np.exp(-s[n:]))}
    for name, x in [
        ("metadata", vec),
        ("base", np.column_stack([vec, s])),
        ("both", np.column_stack([vec, s, p])),
    ]:
        pred[name] = (
            LogisticRegression(C=0.3, class_weight="balanced", max_iter=500)
            .fit(x[:n], y[:n])
            .predict_proba(x[n:])[:, 1]
        )
    for k, v in pred.items():
        out[k] = stats(y[n:], v)
    for a, b in [("general", "pair"), ("base", "both")]:

        def prob(x):
            return np.where(y[n:], x, 1 - x)

        gain = np.log2(prob(pred[b]) / prob(pred[a]))
        out[b + "_gain"] = [
            gain.mean(),
            *np.quantile(w @ gain / w.sum(1), [0.025, 0.975]).tolist(),
        ]
    for fields in [("date", "site", "device"), ("date", "site", "device", "count")]:
        out["_".join(fields)] = matched(test, pred, fields)
    print({k: v for k, v in out.items() if not k.startswith("date")})
    print(out["date_site_device"]["mean"])
    save(HERE / "results.json", out)


if __name__ == "__main__":
    main()
