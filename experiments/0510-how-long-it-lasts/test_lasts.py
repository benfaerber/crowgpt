import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lasts as la  # isort: skip

import numpy as np


def test_onsets_need_room_for_any_duration():
    y = np.array([[1, 1.15], [1.3, 1.8], [22, 22.25], [23, 23.20]])
    q = la.groups(y, np.array([[22.1, 22.2]]))
    assert [v.tolist() for v in q] == [[1], [3]]


def test_identical_times_and_constant_levels_cancel():
    v, n = la.weights(np.array([0.16, 0.28]))
    assert n == 1
    mask = np.where(v[1, 1] > 0)[0]
    assert mask.tolist() == [9, 10, 11, 12]
    assert np.where(v[2, 1] > 0)[0].tolist() == list(range(1, 7))
    assert np.allclose(v.sum(1), 0)
    assert np.allclose(v[0].sum(1), 0)
    y = np.array([[1.0, 1.16], [2.0, 2.28]])
    s = np.ones((1, 145))
    s[0, 100:115] = 3
    s[0, 109:113] *= 4
    g = la.contrasts(y, np.empty((0, 2)), s)[0][2][:, 0]
    np.testing.assert_allclose(g.trace(axis1=1, axis2=2), np.log([4.0, 12.0, 3.0]))
    np.testing.assert_allclose(g[:, ::-1].trace(axis1=1, axis2=2), -np.log([4.0, 12.0, 3.0]))


def test_assignment_matrix_matches_direct_mean():
    t = np.arange(1, 6)
    duration = np.array([0.15, 0.29, 0.28, 0.21, 0.51])
    x = np.random.default_rng(11).normal(size=(5, 30))
    w, n = la.weights(duration)
    assert n == 7
    for assign in (t - 1, np.array([2, 1, 3, 0, 4])):
        v = []
        for i in range(5):
            for j in range(5):
                a, b = duration[[i, j]]
                if b - a < 0.08 - 1e-9:
                    continue
                dif = x[assign[j]] - x[assign[i]]
                dt = np.arange(30) / 50
                v.append(
                    dif[(dt >= a + 0.02 - 1e-9) & (dt < b - 0.02 - 1e-9)].mean()
                    - dif[(dt >= 0.02) & (dt < a - 0.02 - 1e-9)].mean()
                )
        assert np.isclose(np.mean(v), (w[0] * x[assign, : w.shape[-1]]).sum())


def test_null_uses_the_whole_bout():
    w = np.eye(4)[None, None]
    c = la.permute(w, 100, True, np.random.default_rng(2)).ravel()
    assert set(c) == {0, 4}
    s = la.permute(w, 200, False, np.random.default_rng(2)).ravel()
    assert set(s) == {0, 1, 2, 4}
