"""Fit and score one vote per matched caller–recipient session."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Fold:
    train: np.ndarray  # group indices
    test: np.ndarray
    examples: np.ndarray  # file indices


def partitions(d, good, forward=False, minimum=20):
    """Remove both test animals in either role, as well as the block of dates."""
    a, b, block = d["caller"], d["receiver"], d["block"]
    x = np.minimum(a, b)
    y = np.maximum(a, b)
    done = np.zeros(len(a), int)
    for i, j, k in sorted(set(zip(x, y, block))):
        other = (x != i) & (x != j) & (y != i) & (y != j)
        train = np.flatnonzero(good & other & ((block < k) if forward else (block != k)))
        test = np.flatnonzero(good & (x == i) & (y == j) & (block == k))
        if not len(test) or len(train) < minimum:
            continue
        assert not (set(d["day"][train]) & set(d["day"][test]))
        assert not ({i, j} & (set(a[train]) | set(b[train])))
        done[test] += 1
        yield Fold(train, test, np.flatnonzero(np.isin(d["group"], test)))
    if (done > 1).any():
        raise ValueError("A group appeared more than once")


def contrasts(d, include=None):
    """Indices of every departure paired with every stay in the same session."""
    n = len(d["caller"])
    keep = np.ones(len(d["leave"]), bool) if include is None else include
    pairs = []
    for i in range(n):
        active = (d["group"] == i) & keep
        left = np.flatnonzero(active & d["leave"])
        right = np.flatnonzero(active & ~d["leave"])
        if len(left) and len(right):
            pairs.append((np.repeat(left, len(right)), np.tile(right, len(left))))
    if not pairs:
        return np.array([], int), np.array([], int)
    a, b = zip(*pairs, strict=True)
    return np.concatenate(a), np.concatenate(b)


def collapse(g, x, n):
    """Group means. Explicit missingness for any excluded groups."""
    den = np.bincount(g, minlength=n)
    total = np.bincount(g, x, minlength=n)
    return np.divide(total, den, out=np.full(n, np.nan), where=den > 0)


def group_scores(d, p, include=None):
    finite = np.isfinite(p)
    take = finite if include is None else include & finite
    i, j = contrasts(d, take)
    return collapse(d["group"][i], 0.5 + 0.5 * np.sign(p[i] - p[j]), len(d["caller"]))


def rows(d, keep=None):
    flag = np.ones(len(d["leave"]), bool) if keep is None else keep
    return [np.flatnonzero((d["group"] == k) & flag) for k in range(len(d["caller"]))]


def differences(x, index, y):
    """Rows are assignments. Output is draws × groups × features."""
    d = np.zeros((len(y), len(index), x.shape[1]))
    good = np.zeros(len(index), bool)
    for i, g in enumerate(index):
        z = y[:, g].astype(float)
        m = z.sum(axis=1, keepdims=True)
        if not np.all(m == m[0]):
            raise ValueError("Outcome counts differ between assignments")
        if not len(g) or not 0 < m[0, 0] < len(g):
            continue
        good[i] = True
        d[:, i] = (z / m - (1 - z) / (len(g) - m)) @ x[g]
    return d, good


def ridge_matrix(d, w=None):
    """The raw-scale equivalent of scaling by column RMS and penalizing mean loss."""
    n, k = d.shape[-2:]
    if w is None:
        a = d.swapaxes(-1, -2) @ d
        total = n
    else:
        assert d.ndim == 2 and w.ndim == 2 and n == w.shape[1]
        if np.any(w.sum(1) == 0):
            raise ValueError("Draw contains no training groups")
        a = d.T @ (d * w[:, :, None])
        total = w.sum(1, keepdims=True)
    idx = np.arange(k)
    a[..., idx, idx] += np.maximum(a[..., idx, idx], total * 1e-16)
    return a


def estimate(d, w=None):
    rhs = d.sum(axis=-2) if w is None else w @ d
    return np.linalg.solve(ridge_matrix(d, w), rhs[..., None])[..., 0]


def predict(d, x, forward=False, minimum=20):
    valid = np.isfinite(x).all(1)
    delta, good = differences(x, rows(d, valid), d["leave"][None, :])
    fitted = list(partitions(d, good, forward, minimum))
    p = np.full(len(x), np.nan)
    for f in fitted:
        beta = estimate(delta[0, f.train])
        ii = f.examples
        p[ii] = x[ii] @ beta
    return p, fitted


def brief(d, score, include=None):
    valid = np.isfinite(score)
    if include is not None:
        valid &= include
    a, b = contrasts(d, valid)
    g = d["group"]
    gs = np.unique(g[a])
    r = group_scores(d, score, valid)[gs]
    return {
        "groups": len(gs),
        "dates": len(np.unique(d["day"][gs])),
        "callers": len(np.unique(d["caller"][gs])),
        "recipients": len(np.unique(d["receiver"][gs])),
        "departures": len(np.unique(a)),
        "stays": len(np.unique(b)),
        "contrasts": len(a),
        "above": int((r > 0.5).sum()),
        "ties": int((r == 0.5).sum()),
        "mean": float(r.mean()) if len(r) else None,
    }
