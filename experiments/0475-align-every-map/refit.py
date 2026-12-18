import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import json

import numpy as np

sys.path.insert(0, str(HERE.parent / "0474-two-maps-one-rule"))
import map_check as mc  # isort: skip

from math import factorial

from numba import njit
from scipy.spatial import procrustes
from scipy.stats import rankdata


def normalize(a):
    a = a - a.mean(0)
    return a / np.linalg.norm(a)


@njit(cache=True)
def best_score(x, y, p):
    # Squared nuclear norm of the two-dimensional cross-product.
    a = b = c = d = 0.0
    for i in range(len(p)):
        j = p[i]
        a += x[i, 0] * y[j, 0]
        b += x[i, 0] * y[j, 1]
        c += x[i, 1] * y[j, 0]
        d += x[i, 1] * y[j, 1]
    return a * a + b * b + c * c + d * d + 2 * abs(a * d - b * c)


@njit(cache=True)
def stats(x, y, transformed, u, v, p):
    frozen = 0.0
    ranks = 0.0
    for i in range(len(p)):
        j = p[i]
        frozen += x[i, 0] * transformed[j, 0] + x[i, 1] * transformed[j, 1]
        for h in range(i):
            ranks += u[i, h] * v[j, p[h]]
    return frozen, best_score(x, y, p), ranks


@njit(cache=True)
def following(p):
    i = len(p) - 2
    while i >= 0 and p[i] >= p[i + 1]:
        i -= 1
    if i < 0:
        return False
    k = len(p) - 1
    while p[k] <= p[i]:
        k -= 1
    p[i], p[k] = p[k], p[i]
    j = i + 1
    k = len(p) - 1
    while j < k:
        p[j], p[k] = p[k], p[j]
        j += 1
        k -= 1
    return True


@njit(cache=True)
def all_orders(x, y, transformed, u, v):
    p = np.arange(len(x))
    target = stats(x, y, transformed, u, v, p)
    count = 0
    wins = np.zeros(3, np.int64)
    summed = np.zeros(3)
    while True:
        val = stats(x, y, transformed, u, v, p)
        count += 1
        for j in range(3):
            summed[j] += val[j]
            if val[j] >= target[j] - 1.0e-12:
                wins[j] += 1
        if not following(p):
            break
    return count, wins, summed / count, target


def rank_matrix(d):
    i, j = np.triu_indices(len(d), 1)
    out = np.zeros_like(d, dtype=float)
    out[i, j] = normalize(rankdata(d[i, j]))
    return out + out.T


def maps(m, a, ix, own=False):
    b, db = mc.choices(m)
    s, ds = mc.sound(a)
    x = mc.project(mc.shift(b, db if own else 0.0))[0]
    y = mc.project(mc.shift(s, ds))[0][ix]
    return normalize(x), normalize(y), b, s[np.ix_(ix, ix)]


def exact(x, y, b, s):
    _, fy, dis = procrustes(x, y)
    n, c, m, t = all_orders(x, y, fy, rank_matrix(b), rank_matrix(s))
    assert n == factorial(len(x))
    assert np.allclose(t[:2], 1 - dis) and c[0] <= c[1]
    return {
        "orders": n,
        "disparity": float(dis),
        "spearman": float(t[2]),
        "mean_frozen": float(2 - dis - 2 * m[0]),
        "mean_refit": float(1 - m[1]),
        "mean_rho": float(m[2]),
        "counts": c.tolist(),
        "fractions": (c / n).tolist(),
    }


@njit(cache=True)
def score_orders(x, y, perms):
    return np.array([best_score(x, y, p) for p in perms])


def sampling(m, raw, fixed, ix, stage):
    records = [[], [], []]
    for k, (i, j, perms) in enumerate(mc.draws()):
        for r, (stim, own) in enumerate([(raw, False), (fixed, False), (fixed, True)]):
            x, y, _, _ = maps(m[i].sum(0), stim[j].sum(0), ix, own)
            _, aligned, d = procrustes(x, y)
            s = score_orders(x, y, perms)
            frozen = np.square(x - aligned[perms]).sum((1, 2))
            assert np.all(1.0 - s <= frozen + 1.0e-10)
            records[r].append(
                [
                    d,
                    frozen.mean(),
                    (1 - s).mean(),
                    (frozen < d - 1.0e-10).sum(),
                    (s > 1 - d + 1.0e-10).sum(),
                ]
            )
        if k % 100 == 0:
            stage.update(k + 1, 1000)
    out = []
    for t in records:
        d, df, dr, cf, cr = np.array(t).T
        out.append(
            {
                "disparity": float(d.mean() / 11),
                "frozen": float(df.mean() / 11),
                "refit": float(dr.mean() / 11),
                "below": int(cf.sum()),
                "refit_below": int(cr.sum()),
                "relative_frozen": float(1 - d.mean() / df.mean()),
                "relative_refit": float(1 - d.mean() / dr.mean()),
                "draws": len(d),
                "per_draw": 1000,
                "fraction_distribution": mc.summarize(cr / 1000),
            }
        )
    return out


def main():
    stages = ["Read", "Saved", "Corrected", "Both shifted", "Resample"]
    progress = ll.Run("0475 Refit every alignment", stages)
    with progress.stage("Read"):
        m, raw, fixed, ix = mc.studies()
    out = {}
    for tag, s, own in [
        ("Saved", raw, False),
        ("Corrected", fixed, False),
        ("Both shifted", fixed, True),
    ]:
        with progress.stage(tag):
            out[tag] = exact(*maps(m.sum(0), s.sum(0), ix, own))
            print(tag, out[tag], flush=True)
    with progress.stage("Resample") as stage:
        boot = sampling(m, raw, fixed, ix, stage)
        for key, item in zip(stages[1:4], boot, strict=True):
            out[key]["bootstrap"] = item
        assert out["Saved"]["bootstrap"]["below"] == 1681
        (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
