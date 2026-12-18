import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0490-counting-across-species"))
import profiles as pr  # isort: skip

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from math import factorial

import numpy as np
from numba import njit

vs = pr.vs
Run = pr.Run

N = 15
WORKERS = 4


@dataclass(frozen=True)
class Space:
    count: int
    n: int
    size: int
    groups: np.ndarray
    edges: np.ndarray
    start: np.ndarray
    chosen: np.ndarray
    remaining: np.ndarray

    def args(self):
        return (self.groups, self.edges, self.start, self.chosen, self.remaining)


@lru_cache(maxsize=8)
def graph(size, n=N):
    """DAG for unlabeled equal partitions. Always take the group containing the least unused index."""
    if not 1 < size < n <= 15 or n % size:
        raise ValueError("Group size must divide 3..15, at least two items and groups")
    groups = np.array(list(combinations(range(n), size)), np.int32)
    masks = (1 << groups).sum(1).tolist()
    ids = {m: i for i, m in enumerate(masks)}
    ids0 = np.zeros((n, n), int)
    ids0[np.triu_indices(n, 1)] = np.arange(n * (n - 1) // 2)
    a, b = np.triu_indices(size, 1)
    edges = ids0[groups[:, a], groups[:, b]].astype(np.int32)
    starts = [0, 0]
    choices = []
    left = []
    address = {0: 0}
    ways = [1]

    def index(mask):
        if mask not in address:
            count = 0
            pending = []
            first = mask & -mask
            items = [1 << i for i in range(n) if ((1 << i) & mask) and (1 << i) != first]
            for rest in combinations(items, size - 1):
                group = first + sum(rest)
                j = index(mask ^ group)
                pending.append((ids[group], j))
                count += ways[j]
            for pick, j in pending:
                choices.append(pick)
                left.append(j)
            address[mask] = len(ways)
            ways.append(count)
            starts.append(len(choices))
        return address[mask]

    end = index((1 << n) - 1)
    count = factorial(n) // (factorial(size) ** (n // size) * factorial(n // size))
    assert end == len(address) - 1 and ways[end] == count
    return Space(
        count, n, size, groups, edges, *(np.array(v, np.int32) for v in (starts, choices, left))
    )


def normalize(d):
    """Return larger-is-better similarities for unordered pairs at unit residual RMS."""
    if d.ndim != 3 or d.shape[2] != d.shape[1] or d.shape[1] < 3:
        raise ValueError("Expected a batch of distance matrices")
    n = d.shape[1]
    i, j = np.triu_indices(n, 1)
    w = d[:, i, j]
    if not np.isfinite(w).all() or not np.allclose(w, d[:, j, i]):
        raise ValueError("Expected symmetric finite pair distances")
    cent = w - w.mean(1, keepdims=True)
    incidence = np.eye(n)[i] + np.eye(n)[j]
    # A'A = (n-2)I + J. The constant vector is dealt with by centering.
    residual = cent - ((cent @ incidence) / (n - 2)) @ incidence.T
    rms = np.sqrt((residual**2).mean(1, keepdims=True))
    return np.divide(-residual, rms, out=np.zeros_like(residual), where=rms > 1e-12)


@njit(cache=True, nogil=True)
def _best(s, groups, edges, start, chosen, remaining):
    n = len(start) - 1
    score = np.empty(len(groups))
    first = np.empty(n)
    second = np.empty(n)
    step = np.empty(n, np.int32)
    first[0] = 0.0
    second[0] = -np.inf
    width = groups.shape[1]
    # All paths have the same number of groups.
    state = n - 1
    length = 0
    while state:
        length += width
        state = remaining[start[state]]
    rows = np.empty((len(s), length), np.int32)
    values = np.empty((len(s), 2))
    for t in range(len(s)):
        for k in range(len(groups)):
            v = 0.0
            for z in edges[k]:
                v += s[t, z]
            score[k] = v
        for k in range(1, n):
            a = -np.inf
            b = -np.inf
            j = -1
            for h in range(start[k], start[k + 1]):
                tail = remaining[h]
                extra = score[chosen[h]]
                value = first[tail] + extra
                if value > a:
                    b = max(a, second[tail] + extra)
                    a = value
                    j = h
                elif value > b:
                    b = value
            step[k] = j
            first[k] = a
            second[k] = b
        state = n - 1
        label = 0
        while state:
            h = step[state]
            for i in groups[chosen[h]]:
                rows[t, i] = label
            label += 1
            state = remaining[h]
        values[t, 0] = first[n - 1]
        values[t, 1] = second[n - 1]
    return rows, values


def parts(fn, s, g, workers=WORKERS):
    s = np.ascontiguousarray(s, dtype=np.float64)
    if s.ndim != 2 or s.shape[1] != g.n * (g.n - 1) // 2 or not len(s) or not np.isfinite(s).all():
        raise ValueError("Wrong shape or a missing similarity")
    if len(s) < workers or workers < 2:
        return fn(s, *g.args())
    batches = np.array_split(s, workers)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        result = pool.map(lambda rows: fn(rows, *g.args()), batches)
        return tuple(np.concatenate(x) for x in zip(*result, strict=True))


def best(s, g, workers=WORKERS):
    return parts(_best, s, g, workers)


def compare(z, truth, s, vals, size):
    """All partitions have the same number of positive pairs, so precision equals recall."""
    n = z.shape[1]
    i, j = np.triu_indices(n, 1)
    correct = truth[:, i] == truth[:, j]
    guess = z[:, i] == z[:, j]
    count = n * (size - 1) // 2
    assert np.all(correct.sum(1) == count) and np.all(guess.sum(1) == count)
    covered = (guess & correct).sum(1) / count
    expected = (size - 1) / (n - 1)
    ari = (covered - expected) / (1 - expected)
    incidence = np.eye(n)[i] + np.eye(n)[j]
    grouped = (guess ^ correct) @ incidence == 0
    exact = grouped.all(1)
    actual = (s * correct).sum(1)
    assert np.allclose(vals[:, 0], (s * guess).sum(1), atol=1e-10)
    assert np.all(vals[:, 0] + 1e-10 >= actual) and np.all(vals[:, 0] >= vals[:, 1])
    ok = vals[:, 0] - actual < 1e-10
    gap = vals[:, 0] - vals[:, 1]
    return np.column_stack([ari, covered, grouped.mean(1), exact, ok, gap < 1e-10, gap])
