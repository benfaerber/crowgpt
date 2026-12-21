"""Cross-fitted nested probabilities with contributor-held-out scoring."""

import numpy as np
from prefix import by
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

COLS = {
    "pace": [0, 1],
    "time": list(range(5)),
    "level": list(range(7)),
    "spectrum": [0, 1, 2, 3, 4, 7, 8, 9],
    "combined": list(range(10)),
}


def weights(rows, uniform=False):
    if uniform:
        return np.ones(len(rows)) / len(rows)
    refs = by(rows, "ref")
    people = by(rows, "who")
    factors = {k: len(v) * len(by(people[v[0]["who"]], "ref")) for k, v in refs.items()}
    w = np.array([1 / factors[r["ref"]] for r in rows])
    return w / w.sum()


def fit(rows, uniform=False, short=False):
    X = np.array([list(r["t"]) + list(r["x"]) for r in rows])
    y = np.array([r["end"] for r in rows], dtype=int)
    idx = np.array([r["fold"] for r in rows])
    keys = ["time", "combined"] if short else list(COLS)
    ps = {k: np.full(len(y), np.nan) for k in keys}
    for fold in np.unique(idx):
        train = idx != fold
        group = [r for r in rows if r["fold"] != fold]
        w = weights(group, uniform)
        mid = w @ X[train]
        std = np.sqrt(w @ np.square(X[train] - mid))
        x = ((X - mid) / np.maximum(1e-10, std)).clip(-3, 3)
        for k in keys:
            cols = COLS[k]
            model = LogisticRegression(C=0.04, tol=1e-9, max_iter=500)
            model.fit(x[train][:, cols], y[train], sample_weight=w * len(w))
            assert model.n_iter_[0] < 500
            ps[k][~train] = model.predict_proba(x[~train][:, cols])[:, 1]
    assert all(np.isfinite(a).all() for a in ps.values())
    return [r | {"p": {k: float(ps[k][i]) for k in keys}} for i, r in enumerate(rows)]


def loss(rows, col):
    p = np.array([r["p"][col] for r in rows])
    return -np.log2(np.where([r["end"] for r in rows], p, 1 - p))


def gain(rows, uniform=False):
    return weights(rows, uniform) @ (loss(rows, "time") - loss(rows, "combined"))


def paired(rows, col):
    obs = []
    for g in by(rows, "ref").values():
        a = [v["p"][col] for v in g if v["end"]]
        b = [v["p"][col] for v in g if not v["end"]]
        if a and b:
            d = np.subtract.outer(a, b)
            obs.append(
                {"who": g[0]["who"], "rank": np.mean((1 + np.sign(d)) / 2), "n": d.size}
            )
    h = by(obs, "who")
    return {
        "pairs": sum(x["n"] for x in obs),
        "originals": len(obs),
        "recordists": len(h),
        "fraction": np.mean([np.mean([r["rank"] for r in s]) for s in h.values()])
        if h
        else None,
    }


def report(rows, uniform=False):
    w = weights(rows, uniform)
    y = np.array([r["end"] for r in rows])
    out = {
        "n": len(rows),
        "end": sum(int(r) for r in y),
        "originals": len(by(rows, "ref")),
        "recordists": len(by(rows, "who")),
        "rate": w @ y,
    }
    for k in rows[0]["p"]:
        p = np.array([r["p"][k] for r in rows])
        out[k] = {
            "bits": w @ loss(rows, k),
            "accuracy": w @ ((p >= 0.5) == y),
            "auc": roc_auc_score(y, p, sample_weight=w),
            "forecast": w @ p,
            "paired": paired(rows, k),
        }
    out["gain"] = gain(rows, uniform)
    return out


def uncertainty(rows):
    observed = gain(rows)
    groups = by(rows, "who")
    scores = np.array([gain(g) for g in groups.values()])
    assert np.isclose(scores.mean(), observed)
    g = np.random.default_rng(269).choice(scores, (20000, len(scores))).mean(axis=1)
    jack = np.array(
        [gain(fit([r for r in rows if r["who"] != who], short=True)) for who in groups]
    )
    se = np.sqrt((len(jack) - 1) * np.mean(np.square(jack - jack.mean())))
    return {
        "bootstrap": np.percentile(g, [2.5, 97.5]),
        "jackknife": observed + np.array([-1, 1]) * 1.96 * se,
        "delete_range": [jack.min(), jack.max()],
        "positive": int((scores > 0).sum()),
    }
