import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import excess_time as e  # isort: skip
import short_session as a  # isort: skip

import numpy as np
import pytest
from scipy.stats import t as student


def test_minimum_history_and_lower_limit():
    z = e.strength(np.full(7, 30), np.full(7, 9))
    assert z["lower"] is None and not z["positive"]
    assert not e.strength(np.full(8, 3), np.ones(8))["positive"]
    x = np.arange(10)
    n = 5 + x
    q = 2 + 0.15 * x
    v = e.strength(n, q)
    estimates = [np.delete(q, i).sum() / np.delete(n, i).sum() for i in x]
    expected = q.sum() / n.sum() - student.ppf(0.975, 9) * np.std(estimates) * 3
    assert v["lower"] == pytest.approx(expected) and v["positive"]


def test_complete_windows_count_empty_segments_and_cut_the_tail():
    t = np.array([0, 30, 180, 200, 12, 14, 72]) * 1_000_000
    s = np.arange(7) % 2
    g = np.r_[0, 0, 0, 0, 1, 1, 1]
    (x, y, h), n = e.windows(t, s, g, 1)
    assert n == 4 and h.tolist() == [0, 0, 3, 3]
    v = e.batches(x, y, h, n)
    assert v.shape == (4, 2, 5) and np.all(v[1:3] == 0)


def test_missing_side():
    t = np.arange(80) * 3_000_000
    s = g = np.zeros(len(t), int)
    z = e.detail(t, s, g)
    assert z[0]["excess"] is None and z[0]["n"] == 0
    assert z[1]["n"] and z[1]["excess"] == 0 and not z[1]["positive"]
    assert a.accuracy(np.r_[0, 1, 0]) == pytest.approx(2 / 3)


def test_vectorized_estimates_equal_analysis_on_every_subseries():
    rng = np.random.default_rng(410)
    t = np.cumsum(rng.integers(100000, 9_000_000, 4500))
    s = rng.integers(2, size=len(t))
    g = np.zeros_like(s)
    (x, y, h), n = e.windows(t, s, g, 60)
    v = e.batches(x, y, h, n)
    for i in range(n):
        k = h == i
        for r, z in enumerate(e.detail(x[k], y[k], h[k])):
            np.testing.assert_allclose(
                v[i, r], [z["n"], z["excess"], z["quick"], z["blocks"], z["positive"]]
            )


def test_periods_do_not_count_cross_segment_replies():
    t = np.array([0, 3, 7, 7.5, 8, 11]) * 1_000_000
    z = e.detail(t.astype(int), np.array([0, 0, 0, 1, 1, 1]), np.array([0, 0, 0, 1, 1, 1]))
    assert not z[0]["quick"] and not z[1]["quick"]
