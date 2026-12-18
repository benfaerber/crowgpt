import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contact_score as cs  # isort: skip

import numpy as np
import pytest


def test_mean_including_missing_reference():
    group = cs.summary(
        np.array([0, 0, 2, 3]),
        np.array([[0.7, 0, 0.3, 0], [0.4, 0, 0.6, 0], [0.2, 0, 0.8, 0], [0.8, 0, 0.2, 0]]),
        np.array([0, 2]),
    )
    assert group["mean"] == 0.75 and group["mean_with_missing"] == 0.5
    assert group["micro"] == 2 / 3 and group["all_micro"] == 0.5 and group["rank_fraction"] == 0.75
    assert group["bundle"]["one_to_one"] == [0, 2]
    assert group["unknown"] == [3]


def test_conditional_permutations_not_independent_calls():
    ok = cs.exact_assignment(np.eye(4))
    assert ok["orders"] == 24 and ok["at_least"] == 1
    group = cs.summary(np.array([4, 5, 5]), np.eye(6)[[3, 5, 5]], np.array([2, 3, 4, 5]))
    assert group["reassign"]["expected"] == 0.25 and group["mean"] == 0.5
    assert group["bundle"]["first"] == [3, 5]


def test_no_overlap_and_no_duplicate_features():
    d = {"y": np.arange(3), "hash": np.array(["A", "B", "A"])}
    with pytest.raises(AssertionError):
        cs.classify(d, [True, True, False], [False, False, True])
    with pytest.raises(AssertionError):
        cs.classify(d, [True, True, False], [False, True, False], mixed=True)


def test_overlapping_waves():
    rng = np.random.default_rng(84)
    a = rng.standard_normal(500)
    a -= a.mean()
    res = cs.cv.near_copies([a, np.pad(-a * 3, (7, 15)), rng.standard_normal(600)])
    assert res["pairs"] == 3 and res["over_095"] == 1
