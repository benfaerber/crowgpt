import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import counting as c  # isort: skip

from itertools import product

import numpy as np
import pytest


def test_pairwise_distribution():
    for a, b in product([np.array([1.0]), np.array([0.3, 0.4, 0.3]), np.array([0.0, 1.0])], repeat=2):
        gt, tie = c.higher(a, b)
        d = np.outer(a, b)
        assert gt == pytest.approx(np.tril(d, -1).sum())
        assert tie == pytest.approx(d.trace())


def test_competing_counts():
    p = c.distribution(1, 0.5, 1, 0.3, 0)
    assert p == pytest.approx([0.35, 0.5, 0.15])
    q = c.distribution(0, 0, 0, 0, 1.0)
    assert q[0] == pytest.approx(np.exp(-1))
    assert q.sum() == pytest.approx(1)


def test_boundary_and_tie():
    assert list(map(c.errors_to_flip, [-2, -1, 0, 1, 2])) == [3, 2, 1, 1, 2]
    ts = [c.Trial("x", 1, (0, 2), (0, 0), ()), c.Trial("x", 3, (0, 0), (0, 0), ())]
    r = c.simulate(ts, 0.5, 0.5)
    assert r["all_11"] == 0.75 and r["all_5_strict"] == 0.75
    assert r["paired_credit"] == 0.875


def test_missing_baseline_can_only_reduce_difference():
    ts = [c.Trial("x", 1, (1, 3), (0, 0), ()), c.Trial("x", 3, (0, 0), (2, 2), ())]
    z = c.deterministic(ts)
    assert (z["min_correct"], z["max_correct"]) == (1, 2)
