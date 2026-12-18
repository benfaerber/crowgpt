import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import facing as fa  # isort: skip

import numpy as np


def test_angle():
    q = np.zeros((8, 3, 5, 3))
    q[:, 0, 0, 0] = 1
    q[:, 1, 1, 0] = 2
    q[:, 2, 1, 0] = -1
    a = fa.directions(q, 0, 1)
    assert np.allclose(a["face"], [0, 1, -1])
    assert np.allclose(a["closer"], [0, -2, -1])
    assert a["previous"].tolist() == [False, True, False]


def test_previous_and_assignment():
    row = {"next": 2, "sender": 1, "g": 0, "day": 4, "scores": {"face": [1, 0, 2]}}
    z = row | {"next": 0, "scores": {"face": [5, 0, 1]}}
    assert fa.assignment(row, z)["face"] == 5
    assert fa.pvalue([0.6, 0.6, 0.6]) == (1, 8)


def test_pair_by_time():
    def v(t, n, f=0):
        return {"t": t, "next": n, "file": f, "sender": 0, "day": 0}

    e = [v(3, 2), v(45, 1), v(4, 1, 1), v(35, 1)]
    assert fa.match(e) == [(0, 3)]
