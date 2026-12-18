import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rook_sets as rs  # isort: skip
import numpy as np


def test_group_unseen_vs_subset():
    u, a = rs.split(np.array([3, 14]), np.array([3, 6, 7, 13, 14]))
    np.testing.assert_equal(u, [0, 1, 1, 1, 0])
    np.testing.assert_equal(a, [0, 0, 1, 1, 0])
    small = rs.code(np.array([[1, 1, 0]]), 2022)
    assert small[0] > 2**15


def test_stable_ties_and_day_conditioning():
    m = rs.choose(np.array([[1, 1, 1], [0.3, 0.1, 0.8]]), [2, 2])
    np.testing.assert_equal(m, [[1, 1, 0], [1, 0, 1]])
    z = np.array([1, 2, 3, 3])
    d = {"day": np.array([0, 0, 1, 1]), "actual": z, "alone": z, "mixed": z}
    result = rs.permutation(d, z > 0, 9999)
    assert result["expected"] == 0.75 and result["informative"] == 1
    assert 0.46 < result["p"] < 0.54
