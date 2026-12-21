"""Per-file and per-contributor weighting and robust millisecond regression."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0160-rhythm-across-pauses"))
from order import summary
from sequences import consecutive, groups, load, scan

__all__ = [
    "HERE",
    "assess",
    "consecutive",
    "fit",
    "groups",
    "load",
    "predict",
    "scan",
    "scores",
    "weights",
]


def weights(rows):
    c = Counter((r["who"], r["rid"]) for r in rows)
    m = Counter(w for w, k in c)
    return np.array([1 / (m[r["who"]] * c[r["who"], r["rid"]]) for r in rows])


def assess(rows, values):
    g = defaultdict(list)
    for r, v in zip(rows, values, strict=True):
        g[r["who"], r["rid"]].append(v)
    return summary([(w, len(v), np.mean(v, axis=0)) for (w, k), v in g.items()])


def fit(x, y, w):
    # Smooth absolute error by one detector tick. Return coefficients in ms.
    a = np.column_stack([np.ones(len(y)), x])
    sd = np.maximum(a.std(0), 1)
    a = a / sd

    def loss(b):
        d = a @ b - y
        z = np.sqrt(d * d + 100)
        return w @ z, a.T @ (w * d / z)

    opt = minimize(loss, np.zeros(a.shape[1]), jac=True, method="BFGS", tol=0.0001)
    assert opt.success or np.linalg.norm(opt.jac) < 0.001
    return opt.x / sd


def predict(train, test, fields, clamp=False):
    w = weights(train)
    x = np.array([[r[k] for k in fields] for r in train])
    y = np.array([r["target"] for r in train])
    b = fit(x, y, w)
    a = np.array([[r[k] for k in fields] for r in test])
    v = b[0] + a @ b[1:]
    if clamp:
        v = np.maximum(v, [r["dur"] for r in test])
    return v, b.tolist()


def scores(rows, pred, baseline):
    y = np.array([r["target"] for r in rows])
    errors = {k: abs(p - y) for k, p in pred.items()}
    out = {}
    for k, e in errors.items():
        z = np.column_stack([e, e <= 50, e <= 100, errors[baseline] - e])
        out[k] = assess(rows, z)
    return out
