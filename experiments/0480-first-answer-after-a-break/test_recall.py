import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recall as rc  # isort: skip

from types import SimpleNamespace

import numpy as np


def test_no_future_interruption():
    seq = [SimpleNamespace(wait=0, rt=1.01), SimpleNamespace(wait=1, rt=np.nan)]
    assert rc.prediction(seq, 1.0).tolist() == [1, 1]
    assert rc.prediction(seq, 1.01).tolist() == [0, 1]
    assert rc.prediction(seq).tolist() == [0, 1]


def test_shuffle_shares_target_array():
    y = np.array([0, 1, 0, 1])
    c = np.array([0, 0, 1, 1])
    r = rc.pairtest(y, y, 1 - y, c, draws=2000)
    assert r["right"] == 4 and r["at_least"] == 2001 and r["null_avg"] == 4


def test_near_one_of_each():
    items = [
        SimpleNamespace(call="SO", target=y, wait=w, when=t)
        for t, (y, w) in enumerate([(True, True), (False, False), (False, False), (True, False)])
    ]
    m = rc.matches(items)
    assert m["near"] == [0, 1, 1] and m["adjacent"] == m["near"] and sum(m["far"]) == 0
