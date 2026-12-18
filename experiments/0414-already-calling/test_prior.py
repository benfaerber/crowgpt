import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prior as p  # isort: skip

import numpy as np
import pytest


def test_edges():
    times = np.array([10_000_000])
    ages = p.age(
        times, 10_000_000 + np.array([0, 99_999, 100_000, 800_000, 800_001, 2_000_000, 2_000_001])
    )
    r, q = p.classify(ages)
    assert r.tolist() == [False, False, True, True, False, False, False]
    assert q.tolist() == [True, False, False, False, False, False, True]


def test_windows():
    t = 4_000_000 + np.array(
        [-4_000_000, -450_000, 99_999, 100_000, 299_999, 300_000, 500_000, 800_000, 800_001, 2_000_000]
    )
    g = np.zeros(len(t), int)
    slots = {"segment": np.array([0]), "when": np.array([4_000_000])}
    z = p.events(slots, t, g, g == 0, g)
    assert z["primary"][0] == 5 and z["late"][0] == 2 and z["net"][0] == 7
    assert z["early"][0] == 2 and z["middle"][0] == 1 and z["last"][0] == 2
    assert z["age"][0] == 450_000


def test_only_donor_can_assign():
    n = 17
    y = np.arange(n)
    sound = y == 6
    x = {
        "time": y * 500_000,
        "score": y >= 0,
        "piece": y * 0,
        "segment": y * 0,
        "pred": sound,
        "support": y * 0 + 2,
        "votes": sound * 2,
        "detections": y * 0,
        "error": y * 0 + np.inf,
    }
    a = p.occupied(x, 0.5)
    assert a["when"].tolist() == [3_000_000, 5_500_000, 6_000_000]
    assert a["confirmed"].tolist() == [False, True, True]
    x["piece"] = (y > 15).astype(int)
    x["support"][2] = 0
    assert p.occupied(x, 0.5)["when"].tolist() == [5_500_000]


def test_weight():
    y = np.r_[np.ones(4), np.zeros(8), 1]
    code = np.r_[np.arange(4), np.tile(np.arange(4), 2), 0]
    block = np.repeat([0, 1, 2], [4, 8, 1])
    v = p.compare(block, code, y)
    assert v["n"] == [3] * 4 and v["blocks"] == 2
    assert v["outcome"] == pytest.approx([1 / 3] * 4)
    assert p.compare(block, code * 0, y) is None
