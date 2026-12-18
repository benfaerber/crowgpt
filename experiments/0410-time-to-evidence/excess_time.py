"""Estimate reply excess with a five-minute block stability diagnostic."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0397-which-side-listens")]
import listening as ls  # isort: skip

from functools import lru_cache

import numpy as np
from scipy.stats import t as student

MINUTE = 60_000_000
BLOCK = 5 * MINUTE
LO = 100_000
HI = 800_000
QUIET = 2_000_000


def split(g):
    if not len(g):
        return np.empty(0, int), np.empty(0, int)
    start = np.r_[0, 1 + np.flatnonzero(g[1:] != g[:-1])]
    return start, np.r_[start[1:], len(g)]


def windows(t, s, g, minutes):
    """Complete non-overlapping windows. The number includes empty windows."""
    start, end = split(g)
    size = minutes * MINUTE
    m = (t[end - 1] - t[start]) // size
    origin = np.repeat(t[start], end - start)
    local = (t - origin) // size
    keep = local < np.repeat(m, end - start)
    w = local + np.repeat(np.cumsum(m) - m, end - start)
    return (t[keep], s[keep], w[keep]), int(m.sum())


def blocks(t, g):
    """Use the first observed start of each segment as block origin."""
    start, end = split(g)
    origin = np.repeat(t[start], end - start)
    sizes = (t[end - 1] - t[start]) // BLOCK + 1
    return (t - origin) // BLOCK + np.repeat(np.cumsum(sizes) - sizes, end - start)


@lru_cache(maxsize=2000)
def critical(n):
    return float(student.ppf(0.975, n - 1))


def strength(n, y):
    """Jackknife the mean of a list of sums over occupied blocks, weighted by counts."""
    n = np.asarray(n)
    y = np.asarray(y)
    if n.shape != y.shape or not np.all(n > 0) or not np.isfinite(y).all():
        raise ValueError("Expected finite contributions and positive block sample sizes")
    total = int(n.sum())
    z = {"n": total, "blocks": len(n), "positive": False, "excess": None, "lower": None}
    if not total:
        return z
    mu = float(y.sum() / total)
    z["excess"] = mu
    if total >= 25 and len(n) >= 8:
        loo = (y.sum() - y) / (total - n)
        se = float(np.std(loo) * np.sqrt(len(n) - 1))
        z["lower"] = mu - critical(len(n)) * se
        z["positive"] = z["lower"] > 0
    return z


def quick(t, s, g, receiver):
    j, k = split(g)
    # Guarantee separation even for arbitrarily numbered, long segments.
    x = t + np.repeat(np.arange(len(j)), k - j) * (int(np.ptp(t)) + 2 * HI)
    target = x[s == receiver]
    query = x[s != receiver]
    first = np.searchsorted(target, query)
    use = first < len(target)
    lag = target[first[use]] - query[use]
    return (s != receiver).nonzero()[0][use][(lag >= LO) & (lag <= HI)]


def totals(t, s, g):
    """The rows are defined before observing the context or which side is alive."""
    if len(t) != len(s) or len(t) != len(g) or not len(t):
        raise ValueError("Supply at least one time, side and segment")
    if np.any(np.diff(g) < 0) or np.any((np.diff(t) < 0) & (np.diff(g) == 0)):
        raise ValueError("Sort segment and time")
    if not np.isin(s, [0, 1]).all():
        raise ValueError("Use exactly two possible sides")
    return ls.match(t, s, g, QUIET, LO, HI)


def detail(t, s, g):
    table = totals(t, s, g)
    block = blocks(t, g)
    result = []
    for r in (0, 1):
        m = (s != r) & (table[:, 2] > 0)
        hit = table[m, 1]
        baseline = table[m, 3] / table[m, 2]
        group = block[m]
        n = np.bincount(group)
        y = np.bincount(group, weights=hit - baseline)
        z = strength(n[n > 0], y[n > 0])
        z.update(
            calls=int(np.sum(s == r)),
            replies=int(hit.sum()),
            quick=len(quick(t, s, g, r)),
            baseline=float(baseline.mean()) if len(hit) else None,
            rate=float(hit.mean()) if len(hit) else None,
        )
        result.append(z)
    return result


def batches(t, s, g, num):
    out = np.zeros((num, 2, 5), float)
    if not len(t):
        return out
    table = totals(t, s, g)
    block = blocks(t, g)
    for r in (0, 1):
        m = (s != r) & (table[:, 2] > 0)
        y = table[m, 1] - table[m, 3] / table[m, 2]
        w = g[m]
        n = np.bincount(w, minlength=num)
        mu = np.bincount(w, weights=y, minlength=num) / np.maximum(n, 1)
        out[:, r, 0] = n
        out[:, r, 1] = mu
        out[:, r, 2] = np.bincount(g[quick(t, s, g, r)], minlength=num)
        block_n = np.bincount(block[m])
        totals_by_block = np.bincount(block[m], weights=y)
        ix = w[np.r_[True, np.diff(block[m]) != 0]] if len(w) else np.array([], int)
        used = np.bincount(ix, minlength=num)
        out[:, r, 3] = used
        a = block_n > 0
        b, c = block_n[a], totals_by_block[a]
        starts = np.cumsum(used) - used
        for i in np.flatnonzero((n >= 25) & (used >= 8)):
            part = slice(starts[i], starts[i] + used[i])
            d = strength(b[part], c[part])
            assert abs(mu[i] - d["excess"]) < 1.0e-10
            out[i, r, 4] = float(d["positive"])
    return out
