import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import older as o  # isort: skip

from types import SimpleNamespace

import numpy as np


def trial():
    sw = SimpleNamespace(bird=np.arange(3), today=np.array([10, 10, 10]))
    records = {
        (0, 0): {"left": 1, "right": 0, "n": 3},
        (0, 1): {"left": 0, "right": 1, "n": 1},
        (0, 2): {"left": 0, "right": 1, "n": 1},
        (1, 0): {"left": 0, "right": 1, "n": 1},
        (1, 2): {"left": 1, "right": 0, "n": 1},
    }
    v = np.full((2, 11), np.nan)
    for (j, k), r in records.items():
        v[j, k] = r["left"] - r["right"]
    pair = o.tw.Shared(np.array([0, 0]), np.array([1, 2]), records, v)
    lag = np.array([[2, 4, 5], [4, 2, 2], [5, 4, 2]])
    return sw, o.crossed(pair), lag


def test_equal_pairs_even_if_one_has_twice_as_many_contrasts():
    s, c, v = trial()
    ok, sign = o.compare(c, v)
    assert sign.tolist() == [1, 1, 0, 1]
    observed = o.summary(c, s, ok, sign)
    assert observed["n"] == 3 and observed["wins"] == 2 and observed["pairs"] == 2
    assert observed["mean"] == 0 and observed["assignment"] == 0.5
    assert np.isclose(observed["all_rows_mean"], 1 / 3)
    assert o.summary(c, s, ok, -sign)["wins"] == 1


def test_require_all_four_earlier_and_neither_yesterday():
    s, c, v = trial()
    v[1, 0] = 0
    v[2, 2] = 1
    assert o.summary(c, s, *o.compare(c, v)) == {"n": 0}
    assert o.summary(c, s, *o.compare(c, v, 1))["n"] == 1


def test_both_types_must_be_present():
    _, c, v = trial()
    assert c.nx.tolist() == [3, 3, 1, 1] and c.ny.tolist() == [1, 1, 1, 1]
    assert o.four(c, v)[:, 0].tolist() == [2, 4, 4, 2]


def test_only_preceding_undisputed_food_counts():
    a = {
        k: np.array(x)
        for k, x in {
            "session": [0, 0, 1, 2, 3, 4, 5, 6],
            "index": [0, 1, 0, 0, 0, 0, 0, 0],
            "bird": [0, 0, 0, 0, 0, 0, 0, 1],
            "goal": [0, 0, 1, 0, 2, 3, 1, 1],
            "call": [0, 0, 1, 0, 2, 3, 1, 1],
            "day": [1, 1, 2, 3, 4, 5, 9, 1],
            "disputed": [False, False, True, False, False, False, False, False],
            "food": [True, False, True, False, True, True, True, True],
            "box": [1] * 8,
        }.items()
    }
    sw = SimpleNamespace(index=np.array([4]), bird=np.array([0]), old=np.array([2]))
    h = o.histories(a, sw)
    assert h.lag[0, :4].tolist() == [4, 0, 1, 0]
    assert h.future[0, :4].tolist() == [0, 4, 0, 0]
    assert h.food[0, 0] == 1 and h.trials[0, 0] == 3
