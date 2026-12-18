import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import slice_score as ss  # isort: skip

import json
from itertools import product

import numpy as np
import pytest


def fake():
    d = {
        "date": np.array([1, 1, 1, 1, 2, 2, 2, 3, 3]),
        "name": np.array(list("aabbabcac")),
        "tree": np.array([1, 1, 1, 1, 1, 1, 2, 1, 2]),
        "sha": np.arange(9),
        "micros": np.array([100, 110, 103, 117, 105, 130, 107, 102, 115]) * 1000,
        "stem": np.array(list("xxyyzzzzz")),
        "start": np.arange(9) * 40_000_000,
    }
    x = np.array([1, 1, 2, 2, 1, 2, 3, 1, 3])
    matrix = np.abs(x[:, None] - x[None, :]).astype(float)
    labels = ["first", "first_plain", "level", "length"]
    return d, labels, np.dstack([matrix, matrix, -matrix, matrix * 0])


def test_fixed_length():
    ex = ss.fx
    assert ex.frame(4) == 2640
    y = np.arange(3701)
    a, m, b = ex.fixed(y)
    assert len(a) == len(m) == len(b) == 3600
    assert (a[0], m[0], b[0], b[-1]) == (0, 50, 101, 3700)
    with pytest.raises(ValueError):
        ex.fixed(y[:3599])
    assert not ex.intersects([(0, 15), (25, 50)], 15, 25)
    assert ex.intersects([(0, 15), (24, 26)], 15, 25)


def test_matched_windows_and_brute_order():
    d, labels, mat = fake()
    keep = np.ones(9, bool)
    r = ss.support(d, labels, mat, keep)
    assert r["rivals_total"] == 7 and r["rivals"] == 5
    assert r["supported"]["first"] == 1 and r["supported"]["length"] == 0.5
    assert r["filled"]["first"] < 1
    assert r["supported"]["level"] == 0
    for flag in (True, False):
        z = ss.shuffle(d, labels, mat, within=flag, draws=399)
        u = ss.support(d, labels, mat, keep, match=("tree",) if flag else ())
        assert z["score"] == pytest.approx(u["filled"])
        assert abs(z["shuffle_mean"]["first"] - 0.5) < 0.05
        assert z["p"]["length"] == 1
    q = ss.support(d, labels, mat, keep, shared="same_recording")
    assert q["rivals"] == 2
    n = ss.support(d, labels, mat, keep, shared="near")
    assert n["birds"] == 0
    a, b = ss.eligible(d, np.arange(2), np.arange(2, 4), 5)
    assert list(zip(a, b, strict=True)) == [(0, 2)]
    a, b = ss.eligible(d, np.arange(2), np.arange(2, 4))
    assert list(zip(a, b, strict=True)) == list(product(range(2), range(2, 4)))


def test_whole_call_matches_old_analysis():
    here = ss.fx.HERE
    for site in "ab":
        path = here / f"results_{site}.json"
        if path.exists():
            r = json.loads(path.read_text())
            past = json.loads((ss.rd.HERE / f"wild_{site}.json").read_text())
            assert r["None"]["triples"] == past["primary"]["triples"]
            assert r["None"]["supported"]["full"] == pytest.approx(past["primary"]["score"]["voice"])
            assert r["shuffle_5"]["score"]["first"] == pytest.approx(r["5"]["filled"]["first"])
