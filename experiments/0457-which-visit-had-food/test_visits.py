import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import visit_food as vf  # isort: skip

import json

import numpy as np


def test_order_conditioning():
    def row(positive, after, direction):
        return {
            **{k: direction * int(positive) for k in vf.MEASURES},
            "after": after,
            "food": int(positive),
        }

    z = [
        (lab, row(a, 0, d), row(not a, 1, d))
        for lab, a, d in [("experimental", True, 1), ("experimental", False, 1), ("natural", False, 0)]
    ]
    a = vf.reference(z)
    assert a["all"]["orders"] == 8 and a["all"]["as_high"]["beg_ratio"] == 2
    assert a["same_food_order"]["orders"] == 2 and a["same_food_order"]["as_high"]["beg_ratio"] == 1
    assert vf.within(z)["beg_count"] == {"n": 3, "wins": 2, "ties": 1, "rank": 0.5 + 1 / 3}


def test_learn_uses_balanced_rates():
    x = np.arange(6)
    y = np.array([False, False, True, False, True, False])
    assert vf.learn(x, y) == (1, 2)
    assert vf.learn(-x, y, True) == (-1, 2)
    metrics = vf.confusion(y, x >= 2)
    assert metrics["tp"] == 2 and metrics["tn"] == 2 and metrics["balanced"] == 0.75


def test_persisted_counts_audit():
    result = json.loads((vf.HERE / "results.json").read_text())
    raw = result["raw"]
    cases = [(v["group"], v["before"], v["after"]) for v in raw]
    assert vf.within(cases) == result["comparisons"]["all"]
    assert result["audit"]["changed_unique_boxes"] == 18
    assert len(cases) == 30 and result["audit"]["distinct_boxes"] == 28
    assert all(a["after"] == 0 and b["after"] == 1 for _, a, b in cases)
    assert sum(a["food"] + b["food"] for _, a, b in cases) == result["audit"]["food_visits"] == 32
    for k in ("beg_rate", "beg_seconds", "beg_ratio"):
        assert vf.within(cases)[k]["wins"] == 17
        assert vf.within(cases)[k]["ties"] == 1
    assert vf.single(cases)["any"]["fixed"]["fp"] == 8


def test_one_added_to_competing_visit():
    pairs = [("x", {"food": 0, "beg_count": 1, "time": 1}, {"food": 1, "beg_count": 4, "time": 2})]
    a = vf.add_one(pairs)
    assert a["0_0"]["wins"] == 1 and a["0_1"]["ties"] == 1
