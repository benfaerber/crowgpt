import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import season_score as ss  # isort: skip

import numpy as np
import pytest


def test_macro_rank_ties_and_null_product():
    y = np.array([0, 0, 1, 2])
    p = np.array([[0.5, 0.5, 0], [0.4, 0.35, 0.25], [0.2, 0.1, 0.7], [0.33, 0.33, 0.33]])
    rank, null = ss.rank_null(y, p)
    assert rank.tolist() == [0.875, 0, 0.5]
    assert len(null) == 6 and np.isclose(null.mean(), 0.5)
    raw = {"birds": 3, "hit": 2, "n": 4, "first": 1 / 3}
    out = ss.combine([(raw, null), (raw, null)])["pooled"]
    assert out["orders"] == 36 and out["n"] == 8
    assert np.isclose(out["rank"], rank.mean())


def test_unequal_number_of_birds_weighted_across_colonies():
    a = {"birds": 2, "hit": 1, "n": 2, "first": 0}
    b = {"birds": 4, "hit": 2, "n": 4, "first": 1}
    r = ss.combine([(a, np.array([0.8, 0.2])), (b, np.array([0.2, 0.8, 0.5]))])["pooled"]
    assert np.isclose(r["rank"], 0.4) and np.isclose(r["first"], 2 / 3)


def test_enrollment_and_duration_guard():
    x = np.array(["a", "a", "b", "b", "c", "a"])
    data = {
        "year": np.array([2020, 2021, 2020, 2021, 2020, 2022]),
        "name": x,
        "kind": np.array(["winter", "nest", "winter", "nest", "winter", "nest"]),
        "margin": np.array([10, 0, 2, 0, 5, 0]),
        "centered": np.array([True, False, True, True, True, True]),
    }
    a, b = ss.eligible(data, 2020)
    assert np.where(a)[0].tolist() == [0, 2] and np.where(b)[0].tolist() == [1, 3]
    a, b = ss.eligible(data, 2020, True, 5, "center")
    assert np.where(a)[0].tolist() == [0, 4] and np.where(b)[0].tolist() == [3]
    with pytest.raises(AssertionError):
        ss.probabilities({**data, "sha": x}, a, a, "voice")


def test_center_and_gap():
    x = np.arange(9601)
    assert ss.sa.center(x[:9599]) is None
    np.testing.assert_array_equal(ss.sa.center(x), x[:9600])
    assert ss.sa.nearest([], 8) == -1
    assert ss.sa.nearest(np.array([[1000, 2000], [5000, 5100]]), 4100) == 5000
    assert ss.sa.nearest(np.array([[1000, 2000]]), 20_000_000) == -1


def test_end_to_end_transfer_on_known_independent_templates():
    groups = np.repeat([2020, 2022], 8)
    z = np.tile([0, 1, 0, 1], 4)
    date = np.tile(np.repeat(["a", "b"], 4), 2)
    voice = np.eye(2)[z]
    data = {
        "name": np.array(["a", "b"])[z],
        "year": groups,
        "date": date,
        "kind": np.where(date == "a", "winter", "nest"),
        "margin": np.zeros(len(date)),
        "sha": np.arange(len(date)),
        "ear": voice,
        "spectrum": voice,
        "start": np.zeros(len(date)),
        "end": np.full(len(date), 350_000),
    }
    out = ss.combine([ss.evaluate(data, k, pairs=True) for k in ss.sa.YEAR])
    assert out["pooled"]["rank"] == 1 and out["pooled"]["p"] == 0.25 and out["pooled"]["hit"] == 8
    assert out["A"]["assignment"]["paired"]["score"] == 1
