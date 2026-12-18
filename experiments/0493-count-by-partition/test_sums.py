import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sum_groups as sg  # isort: skip

from itertools import permutations

import numpy as np
from scipy.special import logsumexp


def test_sphere_average():
    n = 6
    g = sg.pt.graph(2, n)
    rng = np.random.default_rng(9)
    d = rng.normal(size=(17, n, n))
    s = sg.pt.normalize(d + d.transpose(0, 2, 1))
    z, x = sg.evidence(s, g)
    assert len(z) == len(s)
    # Repeated permutations deliberately count each partition equally.
    p = np.array(list(permutations([1, 1, 2, 2, 3, 3])))
    i, j = np.triu_indices(n, 1)
    a = (p[:, i] == p[:, j]).astype(float)
    a -= a.mean(1, keepdims=True)
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    v = s @ a.T
    for l, t in enumerate(sg.BETA):
        assert np.allclose(x[:, l], logsumexp(v * t, axis=1) - np.log(len(p)))
    assert np.allclose(x[:, 3], v.max(1))


def test_full_cases():
    for k in [3, 5]:
        g = sg.pt.graph(k)
        y = np.repeat(np.arange(15 // k), k)
        d = (y[:, None] != y[None, :]).astype(float)
        s = sg.pt.normalize(np.stack([d, d * 0]))
        z, v = sg.evidence(s, g)
        assert np.allclose(v[1], 0)
        assert np.allclose(v[0, 3], np.sqrt(105))
        assert np.allclose(z[0], y)


def test_combined_counts():
    truth = np.array([np.repeat(np.arange(k), 15 // k) for k in (3, 5)])
    d = (truth[:, :, None] != truth[:, None, :]).astype(float)
    d[:, np.arange(15), np.arange(15)] = np.inf
    x = sg.extract(d, truth)
    assert np.array_equal(x["solved"], np.eye(2))
    assert np.allclose(sg.ranks(x["raw"][:, 1], x["solved"]), 1)
    assert np.allclose(sg.ranks(np.zeros(2), x["solved"]), 0.5)
