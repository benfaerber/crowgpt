import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import listening_log as ll  # isort: skip

from datetime import datetime, timedelta
from types import SimpleNamespace

import numpy as np
import pytest


def log(times):
    return [SimpleNamespace(time=datetime(2016, 1, 1) + timedelta(milliseconds=float(t))) for t in times]


def test_retains_last_and_allows_exact_half_second():
    ids, n, m = ll.accepted(log([0, 499.999, 999.999]))
    assert ids.tolist() == [1, 2] and (n, m) == (1, 0)


def test_candidate_runs():
    ids, _n, m = ll.accepted(log(np.cumsum([0, 6000, 6010, 6010, 6010, 6500, 6010, 6010, 6010, 7000])))
    assert ids.tolist() == [0, 1, 2, 3, 4, 8, 9] and m == 3
    ids, _n, m = ll.accepted(log(np.cumsum([0] + [6010] * 4 + [9000, 6010])))
    assert m == 4 and ids.tolist() == [4, 5, 6]


def test_read_reward():
    row = {
        "time": "2016-01-02 19:45:55",
        "stimulus_name": "/set/yes/Ne_Stim_2_Unknown_11_0000.wav",
        "condition_name": "Rewarded",
        "max_wait": "6.0",
        "correct": "True",
        "response": "False",
        "reward": "True",
        "rt": "nan",
    }
    t = ll.parse(row)
    assert (t.box, t.sound, t.caller, t.rt, t.food) == ("set", "NE", "Unknown_11", -1, True)
    with pytest.raises(AssertionError):
        ll.parse(dict(row, response="True"))
    t = ll.parse(
        dict(row, condition_name="Unrewarded", response="True", reward="False", rt="0:00:01.000123")
    )
    assert t.rt == 1_000_123 and t.interrupt


def test_first_preserves_order_and_listener():
    b = np.array([0, 0, 0, 1])
    s = np.array([2, 1, 2, 2])
    assert ll.first(b, s).tolist() == [True, True, False, True]
    cover = ll.coverage(s, bird=b)
    assert cover["shared"] == 1 and cover["shared_trials"] == 3 and cover["max_birds"] == 2
