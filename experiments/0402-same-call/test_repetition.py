import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import repetition as r  # isort: skip
import numpy as np


def test_before_after_and_repetition():
    x = {
        "t": np.array([0, 2, 2.1, 2.3, 5, 5.8, 7.9, 8.8, 0, 3, 3.4]) * 1e6,
        "side": np.array([1, 0, 0, 1, 0, 1, 0, 1, 0, 0, 1]),
        "segment": np.array([0] * 8 + [1] * 3),
    }
    v = r.responses(x, np.array([1, 4, 6, 8, 9]))
    np.testing.assert_equal(v["use"], [1, 1, 1, 0, 0])
    np.testing.assert_equal(v["answered"], [1, 1, 0, 0, 1])
    np.testing.assert_equal(v["isolated"], [0, 1, 1, 1, 1])


def test_weight_equals_all_discordant_pairs_divided_by_block_size():
    d = {
        "time": np.arange(7) * 1_000_000,
        "day": np.array([1, 1, 1, 1, 2, 2, 3]),
        "old": np.array([1, 1, 0, 0, 1, 0, 0], bool),
        "new": np.array([1, 1, 0, 0, 0, 1, 0], bool),
    }
    x = r.contrast(d)
    assert x["used"] == 6 and x["n"] == 7 and x["blocks"] == 2
    assert np.isclose(x["gain"], 1 / 3)
    d.update(near=d["new"].copy())
    assert r.contrast(d, drop=True)["gain"] == 0.0


def test_shared_sources_and_new_listeners():
    z = r.together(
        {1: {"gain": 1}, 2: {"gain": 0}, 3: {"gain": 1}}, {1: (2, "a"), 2: (2, "b"), 3: (3, "a")}
    )
    assert z["ids"] == [2, 3] and z["source"]["mean"] == 0.75
    assert z["recipient"]["mean"] == 0.5 and z["disjoint"]["mean"] == 0.5


def test_equal_width_deletion():
    import censor

    d = {
        "old": np.array([True, True, False, False]),
        "new": np.array([True, True, True, False]),
        "day": np.zeros(4, int),
        "time": np.arange(4),
        "first_lag": np.array([200, 500, 0, 0]),
        "next_lag": np.array([200, 350, 200, 0]),
    }
    assert censor.count(d, -1)["gain"] == 0.5
    # One original-positive replay survives. One of the two proxy holes
    # also removes the third example half the time.
    assert censor.count(d, 10)["gain"] == 0.25
