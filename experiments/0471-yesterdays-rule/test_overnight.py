import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import overnight as ov  # isort: skip

import numpy as np


def test_calendar_no_crossing_sessions_gap_or_dispute():
    a = {
        "session": np.arange(9),
        "index": np.zeros(9, int),
        "bird": np.array([1] * 4 + [2] * 5),
        "day": np.array([1, 2, 3, 4, 5, 6, 8, 9, 10]),
        "goal": np.array([0, 1, 1, 2, 3, 4, 5, 6, 7]),
        "disputed": np.array([False] * 7 + [True, False]),
    }
    r = ov.calendar(a)
    assert r.index.tolist() == [1, 3, 5]
    assert r.old.tolist() == [0, 1, 3] and r.future.tolist() == [2, -1, -1]


def test_flag_before_reward_and_source():
    a = {
        "session": np.array([0, 0, 1, 1, 1]),
        "index": np.array([0, 1, 0, 1, 2]),
        "goal": np.array([1, 1, 2, 2, 2]),
        "call": np.array([1, 4, 1, 2, 3]),
        "voice": np.array(["A", "B", "A", "B", "Unknown"]),
        "food": np.array([1, 0, 0, 1, 0], bool),
    }
    before, novel, pair = ov.masks(a)
    assert before.tolist() == [True, False, True, True, False]
    assert novel.tolist() == [True, True, False, True, False]
    assert pair.tolist() == [True, True, False, True, True]


def test_two_tied_first_and_unobserved():
    n = np.full((2, 11), 2)
    w = np.zeros_like(n)
    w[0, :3] = 2
    v = ov.candidates(w, n, np.zeros(2, int))
    np.testing.assert_allclose(v["top"].sum(axis=1), 1.0)
    assert v["top"][0, 1] == 0.5 and v["top"][1, 4] == 0.1
    assert np.isclose(v["rank"][0, 1], 8.5 / 9) and v["rank"][1, 2] == 0.5
    assert np.isclose(v["difference"][0, 1], 8 / 9)
    n[1] = 0
    v = ov.candidates(w, n, np.zeros(2, int))
    assert not v["eligible"][1].any() and v["top"][1, 4] == 0.1


def test_relabel_preserves_targets():
    s = ov.Switch(None, None, np.array([1, 2, 3, 4]), np.array([0, 0, 1, 1]), None)
    a = ov.random_labels(s, np.random.default_rng(19), 200)
    assert (np.sort(a[:, :2]) == [1, 2]).all() and (np.sort(a[:, 2:]) == [3, 4]).all()
    assert len(np.unique(a, axis=0)) == 4
