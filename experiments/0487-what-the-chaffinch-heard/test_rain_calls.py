import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rain_calls as rc  # isort: skip

from itertools import product

import numpy as np


def test_silent_pairs_and_censor():
    r = rc.timed([5, 305, 305, 360], [360, 318, 5, 360])
    assert r["only_first"] == 1 and r["neither"] == 1 and r["both"] == 2
    assert r["360"]["wins"] == 2 and r["300"]["wins"] == 1
    assert r["300"]["ties"] == 2


def test_unassigned_blackbird():
    t = np.array([[50, 5, 360], [360, 360, 360], [10, 45, 45]])
    v = rc.last(t)
    assert np.isclose(sum(v), 1) and np.isclose(v[-1], (1 + 1 / 3 + 0.5) / 3)


def test_sign_flip():
    d = np.array([1, 2, 0, 0, -1, 7, 5])
    null = np.array(list(product([-1, 1], repeat=len(d)))) @ d
    assert rc.compare(d)["exact"] == np.mean(abs(null) >= abs(d.sum()))
    assert rc.compare([0] * 20)["sign"] == 1
    assert rc.compare([0] * 20)["exact"] == 1
