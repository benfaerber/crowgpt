"""Infer task order from a single square table of error rates."""

from math import comb, factorial

import numpy as np
from numba import njit


def center(errors):
    a = np.array(errors, float, copy=True)
    if a.ndim != 2 or a.shape[0] != a.shape[1] or not 2 <= len(a) <= 11:
        raise ValueError("Expected a square matrix for 2 to 11 tasks.")
    np.fill_diagonal(a, 0.0)
    if not np.isfinite(a).all():
        raise ValueError("Missing off-diagonal value")
    a -= a.sum(1, keepdims=True) / (len(a) - 1)
    np.fill_diagonal(a, 0.0)
    return a


def score(x, p, decay=0.5):
    return float(sum(x[c, p[j]] * decay ** (i - j - 1) for i, c in enumerate(p) for j in range(i)))


@njit(cache=True, nogil=True)
def search(x, decay, compare_to):
    """Lexicographic enumeration. Reuse only the unchanged prefix score."""
    n = len(x)
    p = np.arange(n)
    best = p.copy()
    weights = np.array([decay**j for j in range(n)])
    partial = np.zeros(n + 1)
    val = -1.0e300
    cnt = ties = above = equal = 0
    offset = 1
    while True:
        for m in range(offset, n):
            a = partial[m]
            for j in range(m):
                a += x[p[m], p[j]] * weights[m - j - 1]
            partial[m + 1] = a
        v = partial[n]
        cnt += 1
        if v > val + 1.0e-12:
            best = p.copy()
            val = v
            ties = 1
        elif abs(v - val) <= 1.0e-12:
            ties += 1
        if v > compare_to + 1.0e-12:
            above += 1
        elif abs(v - compare_to) <= 1.0e-12:
            equal += 1
        h = n - 2
        while h >= 0 and p[h] > p[h + 1]:
            h -= 1
        if h < 0:
            break
        offset = h
        j = n - 1
        while p[j] < p[h]:
            j -= 1
        p[h], p[j] = p[j], p[h]
        j = h + 1
        k = n - 1
        while j < k:
            p[j], p[k] = p[k], p[j]
            j += 1
            k -= 1
    return best, val, cnt, ties, above, equal


def decode(errors, decay=0.5):
    """The primary decoder never takes a true order or a reference score."""
    x = center(errors)
    if not 0 <= decay <= 1:
        raise ValueError("Decay must be between zero and one")
    p, v, n, t, _, _ = search(x, float(decay), np.inf)
    assert n == factorial(len(x))
    return {"order": p.tolist(), "score": float(v), "examined": n, "ties": t}


def adjacency(n):
    """Exact probability of k specified directed links also appearing in a random order."""
    return np.array(
        [
            sum((-1) ** (j - k) * comb(j, k) * comb(n - 1, j) * factorial(n - j) for j in range(k, n))
            / factorial(n)
            for k in range(n)
        ]
    )


def concordance(n):
    dist = np.array([1.0])
    for i in range(2, n + 1):
        dist = np.convolve(dist, np.ones(i) / i)
    return dist
