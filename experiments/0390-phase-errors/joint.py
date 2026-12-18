"""Four periods around two nearby starts. Use microseconds for ties."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0388-between-the-beats")]
import codas as c  # isort: skip

from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations

import numpy as np

S = 1_000_000
DRAWS = 9999


@dataclass(frozen=True)
class Train:
    who: int
    first: int
    gaps: np.ndarray

    @property
    def last(self):
        return self.first + int(self.gaps.sum())


def split(bout, lo=2, hi=8):
    for v, series in bout.voices.items():
        run = []
        for call in series:
            if run and not c.valid(run[-1], call, lo, hi):
                if len(run) >= 3:
                    yield train(v, run)
                run = []
            if call.ok:
                run.append(call)
        if len(run) >= 3:
            yield train(v, run)


def train(v, run):
    t = np.array([round(x.t * S) for x in run], np.int64)
    return Train(v, int(t[0]), np.diff(t))


def choices(x):
    """Unchanged first, then all other cyclic starts, then reversed."""
    n = len(x.gaps)
    step = np.arange(n)
    rotated = x.gaps[(step[:, None] + step) % n]
    periods = np.vstack((rotated, x.gaps[::-1]))
    times = x.first + periods.cumsum(1)
    assert np.all(times[:, -1] == x.last)
    return np.stack([times[:, :-1], periods[:, :-1], periods[:, 1:]], axis=-1)


def eligible(a, b, limit):
    return a.who != b.who and a.last + limit > b.first and b.last + limit > a.first


def score(u, v):
    t, a, x = np.moveaxis(u, -1, 0)
    s, b, y = np.moveaxis(v, -1, 0)
    together = (np.abs(a - b) + np.abs(x - y)) / (2 * S)
    across = (np.abs(a - y) + np.abs(x - b)) / (2 * S)
    now = 0.5 + 0.5 * np.sign(x - a) * np.sign(y - b)
    after = (np.abs((t + x) - (s + y)) <= S).astype(float)
    return np.stack([across - together, together, across, now, after], axis=-1)


def raw(bout, lo=2, hi=8, limit=S, guard=0):
    trains = list(split(bout, lo, hi))
    states = [choices(t)[0] for t in trains]
    for i, j in combinations(range(len(trains)), 2):
        if not eligible(trains[i], trains[j], limit):
            continue
        a, b = states[i], states[j]
        distance = np.abs(a[:, None, 0] - b[None, :, 0])
        m, n = np.where((distance <= limit) & (distance >= guard))
        if len(m):
            yield score(a[m], b[n])


def stats(bouts, seed=390, **kwargs):
    dates = defaultdict(list)
    pooled = []
    counts = defaultdict(int)
    for b in bouts:
        blocks = list(raw(b, **kwargs))
        if not blocks:
            continue
        x = np.vstack(blocks)
        dates[b.day].append(x.mean(axis=0))
        pooled.append(x)
        counts[b.day] += len(x)
    if not pooled:
        return {"n": 0, "bouts": 0}
    data = np.vstack(pooled)
    days = sorted(dates)
    v = np.stack([np.mean(dates[d], axis=0) for d in days])
    return {
        "n": len(data),
        "bouts": len(pooled),
        "days": days,
        "daily_n": [counts[d] for d in days],
        "paired": float(v[:, 1].mean()),
        "crossed": float(v[:, 2].mean()),
        "still_close": float(v[:, 4].mean()),
        "pooled": data.mean(axis=0).tolist(),
        "ties": int(np.count_nonzero(data[:, 3] == 0.5)),
        "positive": int(np.count_nonzero(data[:, 0] > 0)),
        "negative": int(np.count_nonzero(data[:, 0] < 0)),
        "gain": c.evidence(v[:, 0], seed),
        "direction": c.evidence(v[:, 3] - 0.5, seed),
        "agreement": float(v[:, 3].mean()),
    }


def pairs(a, b):
    """Tabulate the total gain at every combination of two cyclic offsets."""
    # a[o,i,0] is a possible anchor i under rotation o of the first train.
    n, m = len(a), len(b)
    first = a.reshape(-1, 3)
    second = b.reshape(-1, 3)
    order = np.argsort(second[:, 0], kind="stable")
    time = second[order, 0]
    start = np.searchsorted(time, first[:, 0] - S)
    stop = np.searchsorted(time, first[:, 0] + S, side="right")
    span = stop - start
    ii = np.repeat(np.arange(len(first)), span)
    jj = order[np.arange(len(ii)) + np.repeat(start - np.cumsum(span) + span, span)]
    weight = score(first[ii], second[jj])[:, 0]
    version = (ii // a.shape[1]) * m + (jj // b.shape[1])
    return (
        np.bincount(version, weights=weight, minlength=n * m).reshape(n, m),
        np.bincount(version, minlength=n * m).reshape(n, m),
    )


def scenario(bout, rng, n):
    trains = list(split(bout))
    versions = [choices(t) for t in trains]
    # The same simulated state for every link to that whale in the run.
    select = []
    for t in trains:
        k = len(t.gaps)
        shift = rng.integers(0, k, n)
        rev = k * rng.integers(0, 2, n)
        select.append(np.r_[0, shift, rev])
    gains = np.zeros(2 * n + 1)
    count = np.zeros(2 * n + 1, int)
    for i, j in combinations(range(len(trains)), 2):
        if not eligible(trains[i], trains[j], S):
            continue
        w, num = pairs(versions[i], versions[j])
        gains += w[select[i], select[j]]
        count += num[select[i], select[j]]
    return count, np.divide(gains, count, out=np.full(len(count), np.nan), where=count > 0)


def combine(x):
    ok = np.isfinite(x)
    count = ok.sum(0)
    return count, np.divide(
        np.nansum(x, axis=0), count, out=np.full(len(count), np.nan), where=count > 0
    )


def reference(bouts, main, update, n=DRAWS):
    rng = np.random.default_rng(390100)
    records = defaultdict(list)
    count = np.zeros(2 * n + 1, int)
    for i, b in enumerate(bouts):
        number, s = scenario(b, rng, n)
        count += number
        records[b.day].append(s)
        update(i + 1, len(bouts))
    days, value = combine(np.stack([combine(np.stack(x))[1] for x in records.values()]))
    np.testing.assert_allclose(value[0], main["gain"]["mean"])
    assert count[0] == main["n"] and np.isfinite(value).all()
    rows = {}
    for k, mask in (("rotate", slice(1, n + 1)), ("reverse", slice(n + 1, None))):
        v = value[mask]
        rows[k] = {
            "mean": float(v.mean()),
            "interval": np.quantile(v, [0.025, 0.975]).tolist(),
            "p": float((1 + (v >= value[0] - 1e-12).sum()) / (n + 1)),
            "mean_n": float(count[mask].mean()),
            "mean_dates": float(days[mask].mean()),
            "draws": n,
        }
    return rows
