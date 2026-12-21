"""Within-train frozen contrasts and controls on the first end and copies."""

from collections import Counter

import numpy as np
from scipy.signal.windows import tukey
from shape import HALF, data, features, hooded, segments, stats
from sklearn.linear_model import LogisticRegression


def vec(x, keys):
    return np.column_stack([x[k] for k in keys])


def fit(g, what="all"):
    time = {"gap", "gap_change"}
    keys = [k for k in g[0]["x"] if what == "all" or ((k in time) == (what == "time"))]
    delta = np.stack([np.diff(vec(r["x"], keys)[-2:], axis=0)[0] for r in g])
    counts = Counter(r["group"] for r in g)
    w = np.array([1 / counts[r["group"]] for r in g])
    scale = np.sqrt(np.average(delta**2, axis=0, weights=w))
    x = np.r_[delta, -delta] / scale
    model = LogisticRegression(C=0.1, fit_intercept=False, tol=1e-9, max_iter=500)
    model.fit(x, np.r_[np.ones(len(g)), np.zeros(len(g))], sample_weight=np.tile(w, 2))
    return {
        "keys": keys,
        "coef": (model.coef_[0] / scale).tolist(),
        "standardized": model.coef_[0].tolist(),
    }


def train():
    dev = data(hooded(0))
    return {k: fit(dev, k) for k in ["all", "time", "sound"]}


def predict(x, model):
    return vec(x, model["keys"]) @ model["coef"]


def nulls(r):
    y, t = segments(r)
    if t[0] < HALF or t[-1] + HALF > len(y):
        return
    clip = y[t[:, None] + np.arange(-HALF, HALF)]
    part = clip[len(t) // 2] * tukey(2 * HALF, 0.2)
    gain = np.sqrt((clip**2).sum(1) / np.sum(part**2))
    u = np.arange(len(t)) * 1056 + 1600
    synth = np.zeros(u[-1] + 1600)
    for j, v in zip(u, gain, strict=True):
        synth[j - HALF : j + HALF] = part * v
    return {
        "group": r["group"],
        "reverse": features(y[::-1], (len(y) - 1 - t)[::-1]),
        "copy": features(synth, u),
    }


def compare(a, b):
    d = np.asarray(a) - b
    return np.where(d > 1e-7, 1.0, np.where(d < -1e-7, 0.0, 0.5))


def ranking(g, model, section="x", full=False):
    pairs = [(r["group"], predict(r[section], model)) for r in g]

    def test(fn):
        return stats([(k, float(fn(x)), 0.5) for k, x in pairs])

    out = {"primary": test(lambda x: compare(x[-1], x[-2]))}
    if full:
        out["earlier"] = test(lambda x: compare(x[-2], x[-3]))
        out["all_previous"] = test(lambda x: compare(x[-1], x[:-1]).mean())
        out["forward"] = test(lambda x: compare(x[-2], x[:-2]).mean())
        out["top"] = stats(
            [(k, float(np.argmax(x) == len(x) - 1), 1 / len(x)) for k, x in pairs]
        )
    return out
