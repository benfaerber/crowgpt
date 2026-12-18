import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import neighbor_count as nc  # isort: skip

import numpy as np


def test_jump_sign_and_membership():
    y = np.repeat(np.arange(5), 5)
    sets, labels = nc.pairs(y, np.random.default_rng(9), "nested", n=13)
    m = (y[:, None] != y[None, :]).astype(float)
    np.fill_diagonal(m, np.inf)
    z, r = nc.measure(m[:, :, None], sets, labels, 0)
    assert np.all(z[0, :, 0] == -1) and np.all(z[1, :, 0] == 1)
    assert np.all(nc.performance(z)[0, :4] == 1)
    assert np.all(r == 1)
    other, _ = nc.measure(m[:, :, None], sets, labels[::-1], 0)
    assert np.array_equal(z, other)
    assert np.allclose(nc.jumps(np.ones((3, 15, 15))), 0)


def test_balanced_votes():
    a = np.array([[-1, 1, 0], [0, -1, 0]])
    b = np.array([[1, 1, 0], [1, -1, 0]])
    score = nc.performance(np.stack([a, b]))
    assert np.allclose(score[:, 0], [0.875, 0.5, 0.5])
    assert np.allclose(score[:, 3], [1, 0.5, 0.5])
    assert np.allclose(score[:, 4], [0.5, 0, 1])
    assert np.allclose(score[:, 5], [0, 0, 1])


def test_uneven_counts():
    y = np.repeat(np.arange(7), 8)
    for mode in ["nested", "independent", "uneven", "scramble"]:
        pairs, ids = nc.pairs(y, np.random.default_rng(10), mode, n=11)
        for a, b in pairs.transpose(1, 0, 2):
            assert len(set(a)) == len(set(b)) == 15
            assert sorted(np.unique(ids[a], return_counts=True)[1]) == (
                [3, 5, 7] if mode == "uneven" else [5] * 3
            )
            assert sorted(np.unique(ids[b], return_counts=True)[1]) == (
                [1, 2, 3, 4, 5] if mode == "uneven" else [3] * 5
            )
            if mode == "nested":
                assert len(set(a) & set(b)) == 9
