"""Identify replay sequences and register clocks using only one side's onsets."""

import numpy as np

BLOCK = 1200.0
RADIUS = 15.0
WIDTH = 0.04


def pairs(x, y):
    """Original starts and differences of all playback onsets within ±15 s."""
    left = np.searchsorted(y, x - RADIUS)
    n = np.searchsorted(y, x + RADIUS) - left
    i = np.repeat(np.arange(len(x)), n)
    j = np.arange(len(i)) + np.repeat(left + n - n.cumsum(), n)
    return x[i], y[j] - x[i]


def histogram(time, lag):
    """One 120 ms peak per 20-minute block and a flat-lag expectation."""
    nb = int(np.ceil(2 * RADIUS / WIDTH))
    row = (time // BLOCK).astype(int)
    col = np.floor((lag + RADIUS) / WIDTH).astype(int).clip(0, nb - 1)
    h = np.bincount(row * nb + col, minlength=nb * (1 + row.max(initial=0))).reshape(-1, nb)
    windows = h[:, :-2] + h[:, 1:-1] + h[:, 2:]
    j = windows.argmax(1)
    peak = windows.max(1)
    excess = peak - h.sum(1) * 3 / nb
    return row, (j + 1.5) * WIDTH - RADIUS, peak, excess


def identify(x, y):
    """Rank candidates without fitting a trend or consulting the partner."""
    total = 0.0
    for day in x.keys() & y.keys():
        t, lag = pairs(x[day], y[day])
        total += histogram(t, lag)[-1].sum()
    n = sum(map(len, x.values()))
    m = sum(map(len, y.values()))
    return float(total / max(1, np.sqrt(n * m)))


def calibrate(time, lag):
    """Estimate an affine clock per day. Trim large residuals, never extrapolate across days."""
    if len(lag) < 3:
        return np.nan, np.nan
    row, centers, peak, excess = histogram(time, lag)
    keep = (np.abs(lag - centers[row]) <= 1.5 * WIDTH) & (peak[row] >= 3) & (excess[row] > 1)
    if keep.sum() < 3:
        return np.nan, np.nan
    use = np.unique(row[keep])
    mid = np.array([np.median(time[keep & (row == k)]) for k in use])
    value = np.array([np.median(lag[keep & (row == k)]) for k in use])
    a, b = np.triu_indices(len(mid), 1)
    if len(a):
        slope = float(np.median((value[a] - value[b]) / (mid[a] - mid[b])))
        slope = np.clip(slope, -0.0002, 0.0002)
    else:
        slope = 0.0
    intercept = float(np.median(value - slope * mid))
    for limit in (0.180, 0.090, 0.050, 0.040):
        near = np.abs(lag - (intercept + slope * time)) <= limit
        if near.sum() < 3:
            break
        t = time[near]
        d = lag[near]
        if np.ptp(t) >= 600:
            centered = t - t.mean()
            slope = np.clip(centered @ (d - d.mean()) / (centered @ centered), -0.0002, 0.0002)
        intercept = float(np.median(d - slope * t))
    return intercept, slope


def nearest(t, ref):
    """Nearest index for each query among sorted references. Earlier wins a tie."""
    assert len(ref) > 0 and np.all(np.diff(ref) >= 0)
    head = np.searchsorted(ref, t)
    a = np.maximum(0, head - 1)
    b = np.minimum(head, len(ref) - 1)
    return np.where(np.abs(t - ref[a]) <= np.abs(t - ref[b]), a, b)


def match(x, y, line, tolerance=0.05):
    """The same event cannot explain two starts on the opposite side."""
    z = x * (1 + line[1]) + line[0]
    if not len(x) or not len(y) or not np.isfinite(z).all():
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0, float), 0
    f = nearest(z, y)
    b = nearest(y, z)
    resid = y[f] - z
    close = np.abs(resid) <= tolerance + 1e-10
    idx = np.flatnonzero(close & (b[f] == np.arange(len(x))))
    count = np.searchsorted(y, z[idx] + tolerance, side="right") - np.searchsorted(y, z[idx] - tolerance)
    rev = np.searchsorted(z, y[f[idx]] + tolerance, side="right") - np.searchsorted(
        z, y[f[idx]] - tolerance
    )
    ambiguity = int(((count > 1) | (rev > 1)).sum())
    return idx, f[idx], resid[idx], ambiguity


def align_day(x, y):
    t, d = pairs(x, y)
    line = calibrate(t, d)
    i, j, residual, ambiguous = match(x, y, line)
    held = 0
    duplicate = []
    for k in (0, 1):
        fit = (((t // BLOCK) % 2) != k) & (t % BLOCK > RADIUS) & (t % BLOCK < BLOCK - RADIUS)
        a, b, _, _ = match(x, y, calibrate(t[fit], d[fit]))
        test = (x[a] // BLOCK) % 2 == k
        held += int(test.sum())
        duplicate.extend(b[test].tolist())
    held -= len(duplicate) - len(set(duplicate))
    summary = {
        "x": len(x),
        "y": len(y),
        "at_50": len(i),
        "ambiguous": ambiguous,
        "held": held,
        "at_20": int((abs(residual) <= 0.02 + 1e-10).sum()),
        "at_100": len(match(x, y, line, 0.1)[0]),
        "line": list(map(float, line)) if np.isfinite(line).all() else None,
    }
    return i, j, residual, summary
