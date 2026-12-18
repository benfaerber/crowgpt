"""Condition on a regular time grid and the empirical distribution of timing deviations."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0390-phase-errors")]
import joint as j  # isort: skip

from collections import defaultdict
from itertools import combinations

import numpy as np

DRAWS = 19999


def rotate_jitter(train):
    # The data live on a microsecond clock. Grid points are rounded individually.
    grid = np.rint(np.linspace(train.first, train.last, len(train.gaps) + 1)).astype(np.int64)
    t = train.first + np.cumsum(train.gaps)[:-1]
    dev = t - grid[1:-1]
    k = np.arange(len(dev))
    shifted = dev[(k[:, None] + k) % len(k)]
    times = np.tile(grid, (len(k), 1))
    times[:, 1:-1] += shifted
    intervals = np.diff(times, axis=1)
    ok = np.all((intervals >= 2 * j.S) & (intervals <= 8 * j.S), axis=1)
    assert ok[0] and np.all(times[:, 1:-1].sum(1) == t.sum())
    return np.stack([times[ok, 1:-1], intervals[ok, :-1], intervals[ok, 1:]], axis=2)


def centre(train, limit=False):
    states = j.choices(train)[:-1].copy()
    means = states[:, :, 0].mean(1)
    delta = np.rint(means[0] - means).astype(np.int64)
    states[:, :, 0] += delta[:, None]
    if limit:
        states = states[np.abs(delta) <= train.gaps.mean() / 2]
    return states


def randomize(bout, rng, method, n):
    tracks = list(j.split(bout))
    configs = [method(tr) for tr in tracks]
    mobile = [len(a) > 1 and bool(np.any(a != a[0])) for a in configs]
    index = [np.r_[0, rng.integers(len(a), size=n)] for a in configs]
    gain = np.zeros((2, n + 1))
    number = np.zeros_like(gain, dtype=int)
    for i, k in combinations(range(len(tracks)), 2):
        if not j.eligible(tracks[i], tracks[k], j.S):
            continue
        scores, totals = j.pairs(configs[i], configs[k])
        q = index[i], index[k]
        rows = slice(0, 2 if mobile[i] and mobile[k] else 1)
        gain[rows] += scores[q]
        number[rows] += totals[q]
    return number, np.divide(gain, number, out=np.full_like(gain, np.nan), where=number > 0)


def ratio(n, z, days):
    keep = np.isfinite(z[1:])
    if not np.isfinite(z[0]):
        return {}
    x = z[1:][keep]
    return {
        "opportunities": int(n[0]),
        "days": int(days[0]),
        "actual": float(z[0]),
        "draws": len(x),
        "mean_days": float(days[1:].mean()),
        "mean_n": float(n[1:].mean()),
        "expected": float(x.mean()),
        "range": np.quantile(x, [0.025, 0.975]).tolist(),
        "p": float((1 + np.count_nonzero(x >= z[0] - 1e-12)) / (len(x) + 1)),
    }


def simulations(bouts, expected, method, seed, update, n=DRAWS):
    rng = np.random.default_rng(seed)
    records = defaultdict(list)
    number = np.zeros((2, n + 1), int)
    for i, b in enumerate(bouts):
        x, y = randomize(b, rng, method, n)
        records[b.day].append(y)
        number += x
        update(i + 1, len(bouts))
    out = {}
    for h, k in enumerate(("all", "mobile")):
        days, scores = j.combine(
            np.stack([j.combine(np.stack(rows)[:, h])[1] for rows in records.values()])
        )
        out[k] = ratio(number[h], scores, days)
    assert (
        out["all"]["opportunities"] == expected["count"]
        and abs(out["all"]["actual"] - expected["gain"]) < 1e-10
    )
    return out


def influence(bouts):
    data = {}
    for b in bouts:
        m = list(j.raw(b))
        if m:
            data[b.idx] = (b, np.vstack(m)[:, 0])

    def vector(group, cap=None, omit=None, min_n=0):
        u = defaultdict(list)
        totals = defaultdict(int)
        for i, (b, x) in data.items():
            if i == omit:
                continue
            key = getattr(b, group)
            totals[key] += len(x)
            u[key].append(x.mean() if cap is None else x.clip(-cap, cap).mean())
        return np.array([np.mean(v) for k, v in sorted(u.items()) if totals[k] >= min_n])

    y = vector("day", 0.25)
    v = vector("unit")
    z = vector("day", min_n=10)
    pooled = np.concatenate([x for b, x in data.values()])
    omit = [vector("day", omit=i).mean() for i in data]
    return {
        "cap": j.c.evidence(y, 391),
        "units": j.c.evidence(v, 391),
        "larger_dates": j.c.evidence(z, 391),
        "median_bout": float(np.median([x.mean() for b, x in data.values()])),
        "positive_bouts": sum(int(x.mean() > 0) for b, x in data.values()),
        "omission_range": [float(min(omit)), float(max(omit))],
        "pooled": float(pooled.mean()),
        "top_10_fraction": float(np.sort(pooled)[-10:].sum() / pooled.sum()),
        "largest": float(pooled.max()),
        "bottom": float(pooled.min()),
    }
