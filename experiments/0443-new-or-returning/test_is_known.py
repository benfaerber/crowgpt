import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import is_known as ik  # isort: skip

from itertools import combinations

import numpy as np
import pytest


def test_midrank_compares_to_direct():
    x = np.array([0.25, 0.5, 0.5, 0.75, 0.26, 0.71])
    for ids in combinations(range(len(x)), 3):
        y = np.isin(np.arange(len(x)), ids)
        d = x[y, None] - x[None, ~y]
        assert ik.pairwise(x, y) == pytest.approx(np.mean((d > 0) + 0.5 * (d == 0)))
    with pytest.raises(ValueError):
        ik.pairwise(x, np.ones(len(x)))


def test_dates_equal_and_uninformative_skipped():
    records = [
        {"date": i, "rows": [{"known": z > 0, "first": abs(z)} for z in vals]}
        for i, vals in enumerate(([4, 5], [3, -2], [0.1, 0.2, -5, -4]))
    ]
    r, q = ik.criterion(records, "first", np.random.default_rng(44), 1000)
    assert r["score"] == 0.5 and len(r["days"]) == 2 and len(q) == 1001


def test_returning_enrollment_includes_prior_days_only():
    y = np.array(list("AABCABCD"))
    d = {
        "name": y,
        "date": np.array([0, 0, 0, 1, 1, 1, 2, 2]),
        "sha": np.arange(8),
        "length": np.array([[1], [2], [5], [3], [1], [6], [3], [7]]),
    }
    r = ik.queries(d, "length")
    assert [s["train"] for s in r] == [3, 6]
    assert [s["gallery"] for s in r] == [2, 3]
    assert ik.count(r)["known"]["n"] == 3 and ik.count(r)["novel"]["n"] == 2
