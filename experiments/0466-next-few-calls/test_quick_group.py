import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import quick_group as qg  # isort: skip

import numpy as np


def test_window():
    times = np.array([0, 2, 4, 6, 7, 10, 11, 12.2])
    files = np.array(["x"] * 6 + ["y", "y"])
    assert qg.window(0, files, times, 5, 2).tolist() == [0, 1, 2, 3]
    assert qg.window(0, files, times, 3, 2).tolist() == [0, 1, 2]
    assert qg.window(3, files, times, 5, 2).tolist() == [3, 4]
    assert qg.window(5, files, times, 5, np.inf).tolist() == [5]
    assert qg.window(7, files, times, 5, 2).tolist() == [7]


def test_median_confidence_not_identity():
    prob = np.array([[0.9, 0.1], [0.1, 0.9], [0.2, 0.8]])
    col, (med, avg, conf, n) = qg.decide(prob, np.arange(3))
    assert col == 1 and n == 3 and med == 0.9
    assert np.isclose(avg, 2.6 / 3) and np.isclose(conf, 1.8 / 3)


def test_unnamed_are_in_denominator():
    z = qg.quality([{"known": True, "calls": 4, "unknown": 1, "same": 1, "right": True, "first": 0.5}])
    assert z["extra"] == 3 and z["wrong"] == 1 and z["known"]["right_accepted"] == 1
