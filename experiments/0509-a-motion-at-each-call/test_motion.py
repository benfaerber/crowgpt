import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motion as mo  # isort: skip

import itertools

import numpy as np


def test_only_large_gap_breaks():
    assert mo.group_by(np.array([0.0, 20, 40.001, 40.1]), 20).tolist() == [0, 0, 1, 1]


def test_times_and_orientation():
    q = np.arange(500)
    a = mo.windows(q, np.array([5.0, 5.01]))
    assert np.array_equal(a[0, mo.MID], np.arange(235, 276))
    assert a[0, 0, 0] == 35
    y = np.stack([a, a - 1, 2 * a], -1)
    assert np.allclose(mo.unit(y), mo.unit(y * 2 + np.arange(3)))
    assert not mo.unit(np.ones_like(y)).any()


def test_similarity_and_draws_against_brute_force():
    r = np.random.default_rng(1)
    z = r.normal(size=(4, 3, 7))

    def direct(indices):
        return np.mean(
            [np.dot(z[i, indices[i]], z[j, indices[j]]) for i, j in itertools.combinations(range(4), 2)]
        )

    for k in itertools.product(range(3), repeat=4):
        assert np.isclose(mo.similarity(z, list(k)), direct(k))
    obs = direct([1] * 4)
    sim = mo.shuffle(z, obs, 37)
    draws = np.random.default_rng(509).integers(3, size=(4, 37)).T
    assert sim["tail"] == sum(direct(k) >= obs - 1e-12 for k in draws) + 1


def test_group_does_not_score_itself():
    r = np.random.default_rng(22)
    g = np.array([0, 0, 0, 1, 2, 2])
    v = r.normal(size=(6, len(mo.SHIFTS), 4))
    w = mo.templates(v, g)
    assert np.allclose(w.mean(1), 0)
    scores, q = mo.held(w, g, v)
    expect = w[1:, mo.MID].mean(0)
    np.testing.assert_allclose(q[:3], v[:3] @ expect)
    np.testing.assert_allclose(scores[0], w[0] @ expect)
    assert np.isclose(scores[:, mo.MID].mean(), mo.similarity(w, mo.MID))


def test_ranks_exclude_self_and_count_ties():
    s = np.zeros((3, 81))
    s[1, 40] = 1
    s[2, 40] = -1
    assert mo.ranks(s).tolist() == [0.5, 1, 0]
