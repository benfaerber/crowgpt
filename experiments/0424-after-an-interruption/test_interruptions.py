import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import interruptions as i  # isort: skip
import adult_audit as audit  # isort: skip

import numpy as np


def test_time_edges_and_nested():
    a = np.array([[62000, 64000], [62200, 62500], [70000, 70700], [75000, 76000]])
    y = np.array([[61000, 61400], [62700, 63000], [64000, 65000], [70000, 70500], [60000, 61000]])
    shifts = np.array([0, 100, 1000, -15000, 60000])
    q = i.count(*a.T, *y.T, shifts, False)
    np.testing.assert_equal(q[:, :, :6], audit.count(a, y, shifts))
    assert q[0, :, 0].tolist() == [3, 1] and q[0, 1, 2] == 1


def test_preserve_session_in_placement():
    draws = i.rolling([np.ones((7, 2, 8), int) * np.arange(7)[:, None, None]], [(0, 0)], 100, 420)
    assert (draws[0] == 0).all()
    assert np.all((draws[1:, 0, 0] > 0) & (draws[1:, 0, 0] <= 6))
    assert np.all(draws[:, 0, 0] == draws[:, 0, 0, 0, 0, None, None])
    assert not draws[:, 1:].any()


def test_no_occurrence_at_earlier_boundary():
    q = i.count(
        np.array([1000]),
        np.array([3000]),
        np.array([1000, 1001, 1500, 3000]),
        np.array([1050, 1100, 2100, 3500]),
        np.array([0]),
        True,
    )
    assert q[0, :, 0].tolist() == [1, 1]
    assert len(i.SHIFTS) == 903 and len(np.unique(i.SHIFTS)) == 903
