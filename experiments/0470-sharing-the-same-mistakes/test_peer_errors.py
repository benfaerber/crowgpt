import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import peer_errors as pe  # isort: skip

import numpy as np


def fake():
    return {
        "session": np.repeat([0, 1, 2], 4),
        "bird": np.repeat([0, 1, 2], 4),
        "box": np.repeat([0, 0, 1], 4),
        "call": np.zeros(12, int),
        "goal": np.repeat([1, 2, 1], 4),
        "stem": np.array([1, 2, 3, 4, 1, 4, 5, 6, 1, 3, 4, 6]),
        "voice": np.array([0, 0, 0, 1, 0, 1, 0, 1, 0, 0, 1, 1]),
        "peck": np.array([0, 1, 1, 0, 1, 0, 0, 0, 0, 1, 0, 1]),
    }


def test_agrees_with_direct_cross_box_estimate():
    v = fake()
    y = 1.0 - v["peck"]
    for mode in ("source", "file", "other"):
        inds, start = pe.blocks([v["session"]])
        codes, sign, n = pe.rows(v, mode)
        z, p, t = pe.score(y, start, codes, sign, n, np.full(12, 1 / 12), 4, 11)
        assert np.array_equal(inds, np.arange(12))
        assert np.allclose([z[:4].mean(), z[4:8].mean(), z[8:].mean()], 0.0)
        for i in range(12):
            peers = (v["box"] != v["box"][i]) & (v["voice"] == v["voice"][i])
            peers &= (v["goal"] == v["goal"][i]) == (mode != "other")
            peers &= (v["stem"] == v["stem"][i]) == (mode == "file")
            assert n[i] == peers.sum() and np.isclose(p[i], z[peers].sum() / (4 + n[i]))
        assert np.isclose(t[0], np.mean(z * p))


def test_short_blocks_and_temporal_order():
    order, starts = pe.blocks([np.array([1, 0, 1, 0, 0, 0, 1])], size=2)
    assert order.tolist() == [1, 3, 4, 5, 0, 2, 6]
    assert starts.tolist() == [0, 2, 4, 6, 7]


def test_ties_split():
    r = pe.rank_pairs(np.array([1, 2, 2, 3]), np.array([0, 0, 1, 1]), np.array([0, 4]), np.zeros(4, int))
    assert r["pairs"] == [0, 1, 3] and r["average_rank"] == 0.875
