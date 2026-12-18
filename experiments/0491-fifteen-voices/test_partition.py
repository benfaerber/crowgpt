import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import partition as pt  # isort: skip

from itertools import combinations

import numpy as np
import pytest


def brute(sim, n, k):
    d = np.zeros((n, n))
    d[np.triu_indices(n, 1)] = sim

    def visit(items):
        if not items:
            yield 0.0
        else:
            for others in combinations(items[1:], k - 1):
                group = (items[0], *others)
                v = sum(d[i, j] for i, j in combinations(group, 2))
                for sub in visit(tuple(i for i in items if i not in group)):
                    yield v + sub

    return np.sort(np.fromiter(visit(tuple(range(n))), float))


def test_agreement_with_exhaustion():
    rng = np.random.default_rng(45)
    for n, k in [(6, 2), (6, 3), (8, 4), (9, 3), (15, 5)]:
        g = pt.graph(k, n)
        s = rng.normal(size=(1, n * (n - 1) // 2))
        vec = brute(s[0], n, k)
        assert len(vec) == g.count
        z, val = pt.best(s, g)
        assert np.allclose(vec[:-3:-1], val[0])
        i, j = np.triu_indices(n, 1)
        assert np.isclose(s[0, z[0, i] == z[0, j]].sum(), vec[-1])


def test_nuisance_invariance_and_labels():
    rng = np.random.default_rng(13)
    n = 15
    for k in (3, 5):
        g = pt.graph(k)
        assert g.count == (1401400 if k == 3 else 126126)
        y = rng.permuted(np.tile(np.repeat(np.arange(n // k), k), (11, 1)), axis=1)
        d = (y[:, :, None] != y[:, None, :]).astype(float)
        u = rng.normal(size=y.shape)
        s = pt.normalize(d + u[:, :, None] + u[:, None, :])
        assert np.allclose(s, pt.normalize(d))
        z, vals = pt.best(s, g)
        v = pt.compare(z, y, s, vals, k)
        assert np.all(v[:, :5] == 1) and np.all(v[:, -1] > 0)
        assert np.allclose(pt.best(s, g, workers=1)[1], vals)
        z, vals = pt.best(s * 0, g)
        v = pt.compare(z, y, s * 0, vals, k)
        assert np.all(v[:, 4:6] == 1) and np.all(v[:, -1] == 0)


def test_shape_guard():
    with pytest.raises(ValueError):
        pt.graph(4)
    with pytest.raises(ValueError):
        pt.best(np.zeros((3, 3)), pt.graph(3))
