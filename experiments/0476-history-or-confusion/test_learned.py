import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import learned as le  # isort: skip

import numpy as np


def sample():
    return le.Cases(
        np.array([0, 1, 1]),
        np.arange(3),
        np.arange(3),
        np.zeros(3, int),
        np.array([[0, 1, 2], [3, 4, 0], [0, 0, 0]]),
        np.array([[10, 3, 4], [11, 2, 4], [7, 1, 1]]),
        np.array([[3, 2, 1], [7, 0, 4], [3, 0, 1]]),
        np.eye(3),
    )


def test_both_directions_and_weights():
    c = sample()
    p = le.pairs(c)
    assert p.n.tolist() == [7, 8, 1] and p.wins.tolist() == [6, 0, 0]
    assert p.left.tolist() == [1, 1, 1] and p.weight.tolist() == [1.0, 0.5, 0.5]
    r = le.report(c, p, np.zeros(3))
    assert r["rank"] == 0.5 and np.isclose(r["bits"], 1.0)


def test_time_thresholds():
    a = np.array([[0, 1, 2, 3, 4, 5, 6, 10, 11, 20]])
    f = le.recency(a)
    assert f.sum() == 9 and np.all(f[0, 0] == 0)
    assert f.argmax(axis=2).tolist() == [[0, 0, 1, 2, 3, 3, 4, 4, 5, 5]]


def test_left_out_responses_do_not_affect_prediction():
    c = sample()
    c.age[:] = [0, 1, 2]
    p = le.pairs(c)
    x = le.design(le.recency(c.age), p)
    y = le.held(c, p, x)
    c.w[1] = [1, 2, 0]
    c.w[2] = [1, 1, 0]
    pp = le.pairs(c)
    yy = le.held(c, pp, x)
    assert not np.isclose(y[0], yy[0]) and np.allclose(y[1:], yy[1:])
