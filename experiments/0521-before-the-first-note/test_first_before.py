import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import before as be  # isort: skip

import itertools

import numpy as np


def test_no_future():
    x = np.random.default_rng(71).normal(size=(70001, 2))
    t = np.array([62000])
    a = be.changes(be.band(x, (12, 23)), t)
    x[62000 - round(be.SR * 0.05) :] = 1.0e15
    assert np.array_equal(a, be.changes(be.band(x, (12, 23)), t))


def test_frame_guard():
    x = np.ones((100, 2))
    t = np.array([40000])
    x[(40000 - round(0.05 * be.SR)) // 512 :] = 1.0e9
    assert np.array_equal(be.changes(x, t, step=512), [[0.0, 0.0]])


def test_anchor_and_overlaps():
    def row(a, k="A", room=False):
        return {
            "segmentType": "room" if room else "transmitter-based",
            "onset": str(a + 1),
            "offset": str(a + 150),
            "channel": k,
            "unsure": "0",
        }

    rows = [
        row(20000),
        row(19800, room=True),
        row(22000),
        row(60000),
        row(60500, "B"),
        row(85000, room=True),
        row(89100, "B"),
    ]
    assert be.starts(rows, ["A", "B"], 96000).tolist() == [[19800, 0]]


def test_stratified_tail():
    who = np.array([0, 1, 1, 0, 0, 1, 1])
    vote = np.array([0, 0.5, 1, 0, 0.5, 0, 1])
    block = np.array([0, 0, 0, 1, 1, 1, 1])
    score = lambda w: np.sum(1 - vote[w == 0])
    a = list(itertools.permutations(who[:3]))
    b = list(itertools.permutations(who[3:]))
    assert np.isclose(
        be.exact(block, who, vote), np.mean([score(np.array(x + y)) >= score(who) for x in a for y in b])
    )
    assert np.isclose(be.exact(block, who, np.full(7, 0.5)), 1.0)
