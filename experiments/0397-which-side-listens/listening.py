"""Place matched baseline times near the start of a calling bout."""

import numpy as np
from numba import njit

SECOND = 1_000_000
BINS = np.array([2, 3, 4, 6, 8, 12, 20, 40], dtype=np.int64) * SECOND
SHIFTS = np.r_[-np.arange(120, 5, -1), np.arange(6, 121)] * 500_000


@njit(cache=True)
def match(t, side, segment, quiet, lo, hi, shifts=SHIFTS):
    """One row per onset. Conditions on the past only, before scoring any future."""
    m = len(t)
    # columns: isolated start, listener reply, number of control times, control replies
    out = np.zeros((m, 4), np.int64)
    begin = 0
    while begin < m:
        end = begin + 1
        while end < m and segment[end] == segment[begin]:
            end += 1
        events = t[begin:end]
        sides = side[begin:end]
        for sender in (0, 1):
            target = events[sides != sender]
            for j in range(1, len(events)):
                if sides[j] != sender:
                    continue
                now = events[j]
                if now - events[j - 1] < quiet or now + hi > events[-1]:
                    continue
                if j + 1 < len(events) and events[j + 1] == now:
                    continue
                idx = np.searchsorted(target, now)
                previous = now - target[idx - 1] if idx else 10**15
                category = np.searchsorted(BINS, previous, side="right")
                row = out[j + begin]
                row[0] = 1
                row[1] = idx < len(target) and lo <= target[idx] - now <= hi
                for d in shifts:
                    fake = now + d
                    if fake < events[0] + quiet or fake + hi > events[-1]:
                        continue
                    i = np.searchsorted(events, fake)
                    if fake - events[i - 1] < quiet:
                        continue
                    k = np.searchsorted(target, fake)
                    prev = fake - target[k - 1] if k else 10**15
                    if np.searchsorted(BINS, prev, side="right") != category:
                        continue
                    row[2] += 1
                    row[3] += k < len(target) and lo <= target[k] - fake <= hi
        begin = end
    return out


def per_receiver(out, side):
    """Position k scores the listener k, observed after the other side initiates."""
    by = []
    for k in (0, 1):
        starts = out[side != k]
        matched = starts[starts[:, 2] > 0]
        v = {"initiations": int(starts[:, 0].sum()), "matched": len(matched)}
        if len(matched):
            v["replies"] = int(matched[:, 1].sum())
            v["actual"] = float(matched[:, 1].mean())
            v["baseline"] = float((matched[:, 3] / matched[:, 2]).mean())
            v["excess"] = v["actual"] - v["baseline"]
            v["controls_per_start"] = float(matched[:, 2].mean())
        by.append(v)
    return by


def compare(t, side, segment, quiet=2, lo=0.1, hi=0.8):
    assert 0 < lo < hi and quiet > 0
    assert np.all(np.diff(segment) >= 0)
    assert np.all((np.diff(t) >= 0) | (np.diff(segment) > 0))
    thresholds = [round(x * SECOND) for x in (quiet, lo, hi)]
    return per_receiver(match(t, side, segment, *thresholds), side)
