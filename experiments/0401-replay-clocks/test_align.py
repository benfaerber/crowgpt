import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import align as a  # isort: skip
import numpy as np


def test_partial_replay_with_jitter_drift_and_extras():
    rng = np.random.default_rng(401)
    x = np.cumsum(rng.uniform(0.3, 30, 2600))
    ix = np.arange(len(x))
    keep = ix % 11 != 0
    actual = x[keep] * (1 + 34e-6) + 0.284 + rng.normal(0, 0.007, keep.sum())
    y = np.sort(np.r_[actual, x[::10] + 0.108])
    ii, jj, res, report = a.align_day(x, y)
    assert len(ii) > 0.98 * keep.sum() and len(set(jj)) == len(jj)
    assert np.median(abs(res)) < 0.01
    assert report["held"] > 0.96 * keep.sum()
    assert abs(report["line"][1] - 34e-6) < 1e-6
    wrong = rng.permutation(x)
    assert a.identify({0: x}, {0: y}) > 10 * a.identify({0: np.sort(wrong + np.arange(len(x)))}, {0: y})


def test_no_extrapolation_from_another_day_or_empty_session():
    x = np.array([2.0, 4.0])
    assert a.identify({0: x}, {1: x}) == 0
    i, _j, _e, r = a.align_day(x, np.array([]))
    assert not len(i) and r["line"] is None and r["held"] == 0


def test_one_to_one_conflicts_and_threshold():
    i, j, d, m = a.match(np.array([0.0, 0.01, 1, 2]), np.array([0.009, 1.05, 2.051]), [0, 0])
    np.testing.assert_equal(i, [1, 2])
    np.testing.assert_equal(j, [0, 1])
    assert m == 1
    np.testing.assert_allclose(d, [-0.001, 0.05])
