import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import keep_call as kc  # isort: skip

import numpy as np


def test_chain():
    rows = [(1, 81, 0, "first", 0), (90, 191, 1, "middle", 1), (201, 235, 1, "last", 2)]
    assert kc.select(rows) == [1]
    assert set(kc.select(rows, order="early")) == {0, 2}
    assert set(kc.select(rows, distinct=True)) == {1, 2}


def test_touch():
    rows = [(1, 50, 0, "f", 0), (70, 100, 1, "s", 1)]
    assert kc.select(rows) == [0, 1]
    assert kc.select(rows, touch=True) == [0]
    assert kc.fit([rows], 2, touch=True).tolist() == [False, True]


def test_table():
    s = kc.confusion(np.array([0, 1, 1, 0, 0], bool), np.array([1, 1, 0, 0, 1], bool))
    assert s["precision"] == 1 / 3
    assert s["sensitivity"] == 0.5
