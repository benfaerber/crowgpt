import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import room_match as rm  # isort: skip

import numpy as np


def test_times_and_tags():
    row = {
        "segmentType": "transmitter-based",
        "onset": "501",
        "offset": "600",
        "channel": "a",
        "unsure": "0",
    }
    rows = [
        row,
        row | {"unsure": "1"},
        row | {"onset": "1"},
        row | {"segmentType": "consolidated", "transmitter": "b"},
    ]
    assert rm.spans(rows, ["b", "a"], 1000) == [(500, 600, 1)]
    assert rm.spans(rows, ["b", "a"], 1000, True) == [(500, 600, 0)]


def test_overlap():
    z = [(10, 20, 1), (15, 19, 1), (20, 24, 0), (23, 29, 1)]
    assert rm.overlaps(z).tolist() == [False, False, True, True]


def test_agreement():
    x = np.random.default_rng(110).normal(size=(2000, 6))
    x[103:153, 2:] = x[100:150, 1, None] * np.array([1.0, -1.0, 2.0, 0.5])
    v = rm.scores(x, [(100, 150, 1)], sr=1000)
    assert np.allclose(v[0][0, 0], 1)
    assert v[1][0, 0].tolist() == [3] * 4
    assert np.all(v[0][0, 0] > v[0][0, 1])


def test_ties_and_splits():
    s = rm.assess(np.array([[0.1, 0.2], [-0.3, -0.4], [0.1, -0.1], [0, 0.2]]))
    assert s["good"] == s["wrong"] == 1
    assert s["coverage"] == s["accuracy"] == 0.5
    assert s["all"] == 0.625 and s["votes"] == [0.625, 0.5]
    assert rm.assess(np.zeros((0, 2)))["accuracy"] is None
