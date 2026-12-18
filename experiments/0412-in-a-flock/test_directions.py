import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import directions as d  # isort: skip

import numpy as np
import pytest


def test_labels_unknown_and_three_member():
    g = d.rooks.Group(tuple("abcd"), ("M",) * 4, ((0, 1, 2),))
    assert d.hit(g, 1, 2)
    assert not d.hit(g, 3, 0)
    r = d.ranks(g, np.zeros((4, 4)))
    assert r["first"] == pytest.approx(2.0)
    assert r["against_same_sex"] == pytest.approx(0.5)


def test_interloper_and_song():
    marks = [
        d.rooks.Mark(t * 100_000, t * 100_000, k, song)
        for t, k, song in [
            (0, "B", False),
            (399, "X", False),
            (399, "A", True),
            (400, "B", False),
            (403, "A", False),
            (700, "B", False),
        ]
    ]
    r = d.dyad(("A", "B"), {"a": marks})
    assert r[0]["n"] == 1 and r[0]["replies"] == 1 and r[0]["calls"] == 1
    assert not any(x["positive"] for x in d.dyad(("C", "D"), {"a": marks}))


def test_empty_predictions():
    assert d.confusion([{"flags": 0, "partner": True, "testable": False}])["precision"] is None
