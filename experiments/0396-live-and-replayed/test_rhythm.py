import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0390-phase-errors")]
import joint as j  # isort: skip
import rhythm as r  # isort: skip
import numpy as np


def merged(a, b):
    t = np.r_[a, b].astype(np.int64)
    s = np.r_[np.zeros(len(a), int), np.ones(len(b), int)]
    order = t.argsort(kind="stable")
    return t[order], s[order]


def test_matches_previous_implementation_and_close_pair_filter():
    rng = np.random.default_rng(824)
    for _ in range(30):
        a, b = [
            j.Train(i, int(rng.integers(0, 500_000)) * 2, rng.integers(200_000, 4_000_001, 20) * 2)
            for i in range(2)
        ]
        u, v = j.choices(a)[0], j.choices(b)[0]
        d = np.abs(u[:, None, 0] - v[None, :, 0])
        ta, tb = merged(*[(x.first + np.r_[0, x.gaps.cumsum()]) // 2 for x in [a, b]])
        out = r.run(ta, tb, np.zeros(len(ta), int), seed=20, draws=1)
        for guard in [False, True]:
            l, h = np.where((d <= 1_000_000) & (d >= 200_000 * guard))
            expected = j.score(u[l], v[h])[:, 0] / 2
            n, values = r.estimates(out, guard)
            assert n[0] == len(expected)
            np.testing.assert_allclose(values[0], expected.mean() if len(expected) else 0, atol=1e-12)


def test_runs_limits_clock_resets_and_missing_splits():
    a = np.array([0, 200_000, 4_200_000])
    t, side = merged(a, a + 500_000)
    z = np.zeros_like(t)
    x = r.run(t, side, z, seed=222, draws=199)
    n, g = r.estimates(x)
    assert n[0] == 1 and g[0] == 3.8
    assert set(n) == {0, 1}
    np.testing.assert_equal(x, r.run(t + 12345, side, z, seed=222, draws=199))
    y = r.run(np.tile(t, 2), np.tile(side, 2), np.r_[z, z + 1], seed=0, draws=0)
    np.testing.assert_equal(y[0], 2 * x[0])
    assert not r.run(t, side, (t > 1_000_000).astype(int), 0, 10).any()
    assert not r.run(t + side, side, z, 0, 0).any()


def test_swapping_sides_and_time_does_not_change_sign():
    t, s = merged([0, 300_000, 1_300_000], [200_000, 1_100_000, 1_400_000])
    z = np.zeros_like(t)
    t[s == 1] -= 480_000
    x = r.run(t, s, z, 3, 1)
    y = r.run(-t[::-1], 1 - s[::-1], z, 3, 1)
    np.testing.assert_equal(x[0], y[0])
    assert r.estimates(x)[1][0] < 0
    assert r.estimates(r.run(np.sort(t), 0 * s, z, 0, 1))[1].sum() == 0
