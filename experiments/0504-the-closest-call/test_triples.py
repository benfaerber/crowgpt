import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import triples as u  # isort: skip

import numpy as np


def example():
    return {
        "call": np.array([1, 2, 1, 3, 1, 1, 1, 2, 2, 3, 3, 3, 1]),
        "index": np.array([0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3, 4]),
        "session": np.array([0] * 8 + [1] * 5),
        "disputed": np.zeros(13, bool),
        "goal": np.zeros(13, int),
    }


def test_crossings_and_same3_excluded():
    a = example()
    x, y, t = u.triples(a)
    assert x.tolist() == [0, 3, 8] and y.tolist() == [1, 4, 9] and t.tolist() == [2, 5, 10]
    a["disputed"][8:] = True
    a["goal"][1] = 2
    assert u.triples(a)[2].tolist() == [5]


def test_offsets():
    a = example()
    assert u.triples(a, 1)[2].tolist() == []
    assert u.triples(a, 2)[2].tolist() == [4]


def test_equal_weight_and_constant_choices():
    row = np.array([0, 0, 1, 1, 1, 2])
    m = np.array([0, 1, 0, 1, 1, 0], bool)
    y = np.array([1, 0, 0, 1, 1, 1], bool)
    s = u.compare(row, m, y, 100)
    assert s["usable"] == 5 and s["n"] == 6 and s["delta"] == 0
    assert s["shuffle"]["p"] == 1
    assert u.compare(row, m, np.ones(len(y), bool), 100)["delta"] == 0
