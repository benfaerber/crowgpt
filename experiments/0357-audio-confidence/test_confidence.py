import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import confidence as c  # isort: skip

import numpy as np
import pytest
from precision import labeled, summarize, uncertainty
from rooks import Group, Mark


def test_boundary():
    p = np.zeros((10, 6))
    p[3:8, 1] = 1
    p[3:8, 5] = 0.5
    p[1, 4] = 1
    assert c.boundary(p, 3, 8) == [0, 1, 0, 0, 1, 0, 1, 0.5, 0, 0]
    with pytest.raises(ValueError):
        c.boundary(p, 1, 11)
    assert len(c.boundary(p, 0, 10)) == 10


def test_tenth_rounded_up_and_ties_stable():
    days = np.array([0] * 11 + [1] * 5 + [3])
    p = np.r_[np.zeros(11), np.arange(5), 0]
    np.testing.assert_array_equal(np.flatnonzero(c.decile(p, days)), [0, 1, 15, 16])


def test_reference_and_one_unknown_call():
    f = "20200201_a"
    g = Group(("a", "b", "c"), ("Male", "Female", "Female"), ((0, 1),))
    files = {
        f: [
            Mark(i * 400000, i * 400000 + 200000, k, False) for i, k in enumerate(["a", "b", "Inc", "c"])
        ]
    }
    part = {
        "stem": np.array([f] * 3),
        "date": np.array([f[:8]] * 3),
        "start": np.arange(3) * 400000,
        "end": np.arange(3) * 400000 + 200000,
    }
    raw = {"pairs": np.array([[0, 1], [1, 2], [400000, 400000]])}
    view = {
        "indices": np.arange(2),
        "names": np.array([[0, 1], [1, 2]]),
        "pairs": raw["pairs"].T,
        "date": part["date"][:2],
        "stem": part["stem"][:2],
    }
    keys, d = labeled(g, files, part, raw, view)
    np.testing.assert_array_equal(d[f[:8]], [2, 1, 1, 1])
    assert keys["right"].tolist() == [True, False]
    out = summarize({**view, **keys}, np.ones(2, bool), sum(d.values()))
    assert out["precision"] == out["recall"] == 0.5
    assert out["precision_mate"] == 1 and out["off_target_types"] == {"unknown": 1}
    none = summarize({**view, **keys}, np.zeros(2, bool), sum(d.values()))
    assert none["precision"] is None and none["recall"] == 0
    assert uncertainty([none], list(d), np.random.default_rng(11))["precision"] == {
        "valid": 0,
        "ci": None,
    }


def test_identity_permutation_invariance():
    rng = np.random.default_rng(357)
    part = {
        "stem": np.array(["f"] * 3),
        "date": np.array(["d"] * 3),
        "start": np.arange(3) * 400000,
        "end": np.arange(3) * 400000 + 200000,
        "channels": np.full(3, 4),
        "mic": np.arange(3),
        "db": rng.normal(size=(3, 4)),
        "gcc": rng.normal(size=(3, 4)),
        "ear": rng.normal(size=(3, 6)),
        "spectrum": rng.normal(size=(3, 10)),
        "confidence": np.ones(3),
    }
    raw = {k: part[k] for k in ("stem", "start", "end")}
    raw.update(
        pairs=np.array([[0, 1], [1, 2], [400000, 400000]]),
        switch=np.ones(2),
        broad=np.eye(3) * 0.7 + 0.1,
        voice=np.eye(3) * 0.4 + 0.2,
    )
    extra = rng.normal(size=(3, 5))
    a = c.design(part, raw, extra)
    b = c.design(part, {**raw, **{k: raw[k][:, [1, 2, 0]] for k in ("broad", "voice")}}, extra)
    assert not np.array_equal(a["names"], b["names"])
    np.testing.assert_allclose(a["features"], b["features"])
