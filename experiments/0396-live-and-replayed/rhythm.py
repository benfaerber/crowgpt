"""Linear-space circular shifts of two annotated onset series, in microseconds."""

import numpy as np
from numba import njit

LO, HI, LIMIT, GUARD = 200_000, 4_000_000, 500_000, 100_000
DRAWS = 1999


def runs(t, segment):
    """Store complete runs of ≥2 periods. Row order is preserved by each shift."""
    dt = np.diff(t)
    ok = (dt >= LO) & (dt <= HI) & (segment[1:] == segment[:-1])
    starts, ends = np.nonzero(np.diff(np.r_[False, ok, False]))[0].reshape(-1, 2).T
    keep = ends >= starts + 2
    starts, ends = starts[keep], ends[keep]
    # Prepend a run number to each onset. A huge time gap separates segments.
    begins = t[starts]
    offsets = np.r_[0, (ends - starts).cumsum()]
    steps = np.repeat(starts - offsets[:-1], ends - starts) + np.arange(offsets[-1])
    return begins, offsets, dt[steps]


@njit(cache=True)
def arrange(begins, offsets, periods, shift, result):
    """At every new interior start store its time and two consecutive gaps."""
    row = 0
    for i in range(len(begins)):
        left, end = offsets[i], offsets[i + 1]
        start = left + np.random.randint(end - left) if shift else left
        pos = begins[i]
        for _ in range(end - left - 1):
            prev = periods[start]
            pos += prev
            start += 1
            if start == end:
                start = left
            result[row, 0] = pos
            result[row, 1] = prev
            result[row, 2] = periods[start]
            row += 1


@njit(cache=True)
def sweep(a, b):
    """Count all pairs in the sliding window. Each side advances only forward."""
    n = 0
    m = 0
    real = 0
    swapped = 0
    guard = 0
    signs = 0
    j = 0
    for i in range(len(a)):
        t, x, y = a[i]
        while j < len(b) and b[j, 0] < t - LIMIT:
            j += 1
        k = j
        while k < len(b) and b[k, 0] <= t + LIMIT:
            s, v, w = b[k]
            r = abs(x - v) + abs(y - w)
            c = abs(x - w) + abs(y - v)
            n += 1
            real += r
            swapped += c
            signs += np.sign(x - y) * np.sign(v - w)
            if abs(t - s) >= GUARD:
                m += 1
                guard += c - r
            k += 1
    return n, real, swapped, signs, m, guard


@njit(cache=True)
def shifted(first, second, seed, draws):
    np.random.seed(seed)
    a = np.empty((len(first[2]) - len(first[0]), 3), dtype=np.int64)
    b = np.empty((len(second[2]) - len(second[0]), 3), dtype=np.int64)
    out = np.empty((draws + 1, 6), dtype=np.int64)
    for i in range(draws + 1):
        arrange(first[0], first[1], first[2], i > 0, a)
        arrange(second[0], second[1], second[2], i > 0, b)
        out[i] = sweep(a, b)
    return out


def run(t, side, segment, seed, draws=DRAWS):
    """Segment is a chronologically ordered vector of integer segment IDs."""
    assert len(t) == len(side) == len(segment)
    assert np.all(np.diff(segment) >= 0)
    for k in [0, 1]:
        index = side == k
        assert np.all((np.diff(t[index]) > 0) | (np.diff(segment[index]) > 0))
    # Assign disjoint clocks, even when elapsed time resets between days.
    clock = t - np.min(t, initial=0)
    padded = clock + segment * (np.max(clock, initial=0) + 2 * LIMIT)
    series = [runs(padded[side == k], segment[side == k]) for k in (0, 1)]
    return shifted(*series, seed, draws)


def estimates(rows, guard=False):
    """One value per draw in seconds, zero when a draw has no observations."""
    n, r, c, _signs, m, guard_total = rows.T
    total, count = (guard_total, m) if guard else (c - r, n)
    return count, np.divide(total / 2e6, count, out=np.zeros_like(count, float), where=count > 0)
