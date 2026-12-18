import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import call_match as cm  # isort: skip
import numpy as np


def test_no_pair_uses_another_day_or_adjacent_seconds():
    x = {"day": np.array([0, 0, 0, 0, 1]), "time": np.array([0, 1, 4, 710, 2]) * 1000000}
    a, b = cm.pairs(x)
    np.testing.assert_equal(a, [0, 1])
    np.testing.assert_equal(b, [2, 2])


def test_matching_and_inversion():
    x = {"day": np.zeros(5), "time": np.arange(5) * 4000000, "a": np.eye(5), "b": np.eye(5)}
    w = cm.association(x)
    assert cm.compare(x, w)["score"] == 1
    assert cm.compare({**x, "b": -x["b"]}, w)["score"] == 0
    assert cm.compare(x, 0 * w)["ties"] == 10
    assert cm.compare(x, w, "later")["n"] == 6
