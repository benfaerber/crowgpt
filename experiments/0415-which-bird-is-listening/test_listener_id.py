import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import listener_id as l  # isort: skip

import numpy as np
import pytest


def test_limits_breaks_no_search_past_fast_response():
    t = np.array([0, 2000, 2060, 2300, 4300, 4600, 5100, 8000, 0, 2000, 2200, 2400]) * 1000
    s = np.array([0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 1, 0])
    g = np.repeat([0, 1], [8, 4])
    a, b = l.charts(t, s, g)
    assert a["main"].size == 0 and b["main"].tolist() == [800_000]
    assert b["n"] == a["n"] == 1 and a["reverse"].tolist() == [800_000]


def test_compare_isolated_starts_with_0397():
    rng = np.random.default_rng(415)
    s = rng.integers(2, size=2000)
    g = np.repeat(np.arange(10), 200)
    t = np.cumsum(rng.integers(0, 30, size=s.size) * 100_000)
    x = l.charts(t, s, g)
    m = l.et.totals(t, s, g)
    for i in (0, 1):
        assert x[i]["n"] == m[s != i, 0].sum() > 0
        assert len(x[i]["main"]) == m[s != i, 1].sum() > 0


def test_equal_probability_ties():
    d = np.array([[1.0, 2, 2, 2, 3], [0, 0, 0, 0, 0]])
    mat = l.score_matrix(d)
    np.testing.assert_allclose(mat["rank"][0], [1, 3, 3, 3, 5])
    np.testing.assert_allclose(mat["wins"][0], [1, 0.5, 0.5, 0.5, 0])
    np.testing.assert_allclose(mat["top3"][0], [1, 2 / 3, 2 / 3, 2 / 3, 0])
    np.testing.assert_allclose(mat["top1"][1], [0.2] * 5)
    np.testing.assert_allclose(mat["wins"][1], [0.5] * 5)


def test_histograms():
    v = {"main": np.array([100000, 149999, 800000])}
    x = l.transform(v, "main")
    assert x.shape == (14,) and np.dot(x, x) == pytest.approx(1.0)
    assert np.square(x)[[0, 1, 12, 13]] == pytest.approx(np.array([6, 2, 1, 3]) / 12)
    np.testing.assert_allclose(x, l.transform(l.pool([v, v]), "main"))
    assert np.isnan(l.transform({"main": np.array([])}, "main")).all()


def test_one_vote_per_listener():
    x = [l.Row(i, "fixed", p, {}, 0) for i, p in enumerate([0, 0, 1])]
    d = np.array([[0, 1, 2], [0, 2, 1], [1, 2, 0]])
    v = l.assess(x, d)
    assert v["wins"] == 0.5 and v["top1"] == 0.5 and v["top1_trials"] == 2
    assert v["restricted"] == 0.5
