import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import competitors as c  # isort: skip

import numpy as np


def test_pair_reduces_to_same_score():
    rng = np.random.default_rng(413)
    t = np.cumsum(rng.integers(0, 33, 700)) * 100000
    s = rng.integers(2, size=len(t))
    x = c.match(t, s, 2, False)
    ref = c.et.totals(t, s, np.zeros_like(s))
    assert ref[:, 2].sum() > 100
    indices = np.arange(len(t)), 1 - s
    keep = ref[:, 2] > 0
    np.testing.assert_array_equal(x[indices][keep], ref[keep][:, [2, 1, 3]])
    assert np.all(x[indices][~keep, 0] == 0)


def test_same_bird_repeats_unknowns_and_multiple_firsts():
    t = np.array([50, 100, 600, 700]) * 1000
    s = np.array([0, 0, 2, 1])
    assert c.winner(t, s, 0, 0, 0, False) == 2
    assert c.winner(t, s, 0, 0, 0, True) == -1
    assert c.winner(t, np.array([0, 0, -1, 2]), 0, 0, 0, False) == -1
    t[-1] = t[-2]
    assert c.winner(t, s, 0, 0, 0, False) == -1
    assert c.winner(t, np.array([0, 0, 2, 0]), 0, 0, 0, False) == 2


def test_global_quiet():
    t = np.array([0, 1900, 2000, 2300, 5000, 5400, 5800, 9000]) * 1000
    s = np.array([1, 2, 0, 1, 0, 1, 2, 1])
    x = c.match(t, s, 3, False)
    assert x[2].sum() == 0
    assert x[4, :, 1].tolist() == [0, 1, 0]
