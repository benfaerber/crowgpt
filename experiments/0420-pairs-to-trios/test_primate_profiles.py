import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import primate_profiles as p  # isort: skip

import numpy as np
import pytest

m = p.mt


def test_clock_boundaries():
    np.testing.assert_equal(p.bin_index(np.array([0, 19, 20, 260, 280]), 40), [0, 0, 1, 13, 13])
    with pytest.raises(ValueError):
        p.bin_index(np.array([281]), 40)


def test_repair_by_earlier_mark_only():
    a = np.array([[5, 10], [40, 30]])
    with pytest.raises(ValueError):
        m.frames(a, np.array([[31, 40]]))
    fixed, n = m.frames(a, np.array([[30, 40]]))
    assert n == 1 and fixed.tolist() == [[5, 10], [30, 40]]
    assert a[1, 0] == 40


def test_overlaps_repeats_and_ties():
    calls = tuple(
        m.Call(a, b, c)
        for a, b, c in [
            (2, 8, 1),
            (7, 12, 2),
            (15, 19, 0),
            (23, 28, 1),
            (23, 26, 2),
            (29, 31, 1),
            (35, 38, 1),
            (38, 41, 2),
            (111, 113, 0),
            (184, 185, 2),
        ]
    )
    g = m.Group(1, 1, (0, 1, 2), calls)
    assert [w for _, _, w in m.adjacent(g, 10)] == [0, 70]
    r = p.features([g], 10, {(1, 2)})
    assert r[0]["number"] == 1 and r[2]["number"] == 0


def test_verified_direction():
    g = m.Group(1, 1, (1, 2), (m.Call(20, 40, 1),))
    assert m.check_features([["1", "2", "1", "2", 0, 0, 0, 0, "2"]], [g], 10) == 1
    with pytest.raises(ValueError):
        m.check_features([["1", "1", "2", "2", 0, 0, 0, 0, "2"]], [g], 10)


def test_truncate_uses_end():
    a = m.Group(1, 1, (0, 1), (m.Call(3, 18000, 0), m.Call(18000, 18001, 1)))
    assert len(p.bouts(a, 10, True).calls) == 1
