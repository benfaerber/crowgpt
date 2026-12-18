"""Pair exchanges within a recording, comparing two durations at the same elapsed time."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0428-delaying-the-next-turn")]
import other_pairs as op  # isort: skip

pe = op.pe
Run = op.Run

from bisect import bisect_right
from dataclasses import dataclass, replace

import numpy as np

SPECS = {
    "main": {},
    "tight": {"own": 375, "lag": 375},
    "wide": {"own": 1500, "lag": 1500},
    "different": {"length": 1500},
    "later": {"later": True},
    "unique": {"unique": True},
    "close_lag": {"lag": 100},
    "post_near": {"limit": 120000},
    "post_history": {"past": True},
    "post_limit_both": {"limit": 120000, "past": True},
}
T, A, LAG, B, D, PA, PB = range(7)


@dataclass(frozen=True)
class Events:
    subject: int
    file: int
    x: np.ndarray


def reverse_family(rec):
    s = rec.session
    flip = tuple(sorted(replace(c, who=2 if c.who != 2 else 0) for c in s.calls))
    return op.Record(rec.partner, rec.unit, rec.key, replace(s, calls=flip))


def episodes(rec):
    states, a = pe.risk(rec.session)
    x = []
    for s in states:
        if not s.eligible() or not 0 <= s.lag < 5000:
            continue
        i = bisect_right(a, s.young)
        wait = a[i] - s.young if i < len(a) else pe.INF
        x.append([s.young, s.v.duration, s.lag, s.finish - s.young, wait, s.v.recent, s.v.young_recent])
    return Events(rec.unit, rec.key, np.array(x, int).reshape(-1, 7))


def pairs(x, own=750, lag=750, length=750, later=False, unique=False, limit=600000, past=False):
    i, j = np.triu_indices(len(x), 1)
    dt = x[j, T] - x[i, T]
    take = (
        (dt >= 20000)
        & (dt <= limit)
        & (abs(x[j, A] - x[i, A]) <= own)
        & (abs(x[j, LAG] - x[i, LAG]) <= lag)
        & (abs(x[j, B] - x[i, B]) >= length)
        & (x[i, LAG] >= 2000 * int(later))
        & (x[j, LAG] >= 2000 * int(later))
    )
    if past:
        take &= (np.abs(x[i, PA] - x[j, PA]) <= 1) & (np.abs(x[i, PB] - x[j, PB]) <= 1)
    # Both episode clocks need coverage to two seconds after the longer call.
    take &= x[j, T] + np.maximum(x[j, B], x[i, B]) + 2000 <= pe.END
    i = i[take]
    j = j[take]
    if unique:
        used = set()
        keep = []
        for k, (a, b) in enumerate(zip(i, j)):
            if a not in used and b not in used:
                keep.append(k)
                used.update([a, b])
        i = i[keep]
        j = j[keep]
    longer = x[i, B] > x[j, B]
    return np.where(longer, i, j), np.where(longer, j, i)


KEYS = (
    "five",
    "ten",
    "capped_ms",
    "short_end",
    "long_end",
    "plus_two",
    "own_plus_two",
    "own_end",
    "previous_a_ms",
    "lag_ms",
    "duration_ms",
    "previous_a",
    "previous_b",
    "time_s",
    "after_long_end",
)


def outcomes(x, u, v):
    z = x[np.stack([u, v])]
    d = z[:, :, D]
    short = z[1, :, B]
    long = z[0, :, B]
    after = (d < long + 2000).astype(float)
    after[:, (d < long).any(0)] = np.nan
    w = np.stack(
        [
            d < 5000,
            d < 10000,
            np.minimum(d, 10000),
            d < short,
            d < long,
            d < long + 2000,
            d < z[:, :, B] + 2000,
            d < z[:, :, B],
            z[:, :, A],
            z[:, :, LAG],
            z[:, :, B],
            z[:, :, PA],
            z[:, :, PB],
            z[:, :, T] / 1000,
            after,
        ],
        axis=2,
    )
    return w.transpose(1, 0, 2)
