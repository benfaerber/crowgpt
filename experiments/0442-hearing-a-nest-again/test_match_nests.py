import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import match_nests as mn  # isort: skip

import numpy as np
import pytest


def fold(i=0, j=1):
    return (
        i,
        j,
        np.array(["a", "b"]),
        np.array(["b", "a", "a"]),
        np.array([[0.2, 0.8], [0.7, 0.3], [0.5, 0.5]]),
        {"a": 0, "b": 0},
    )


def test_reference_consistent_when_middle_date_reused():
    f = [fold(), fold(1, 2), fold(0, 2)]
    r = mn.reference(f, None, None, True)
    assert r["assignments"] == 8 and r["p"] == 0.25
    assert r["score"] == 0.875 and r["mean"] == 0.5
    assert mn.summarize(f)["rank"] == r["score"]


def test_new_queries_and_rival_restrictions():
    f = (
        0,
        1,
        np.array(["a", "b", "x"]),
        np.array(["a", "b", "c"]),
        np.array([[0.3, 0.2, 0.5], [0.1, 0.5, 0.4], [0.1, 0.1, 0.8]]),
        {"a": 1, "b": 2, "x": 1},
    )
    assert mn.summarize([f])["rank"] == 0.75
    assert mn.summarize([f])["first"] == 0.5
    assert mn.summarize([f])["new_calls"] == 1
    assert mn.summarize([f], "tree")["rank"] == 0
    assert mn.summarize([f], "mutual")["rank"] == 1
    assert mn.reference([f], None, None, True)["mean"] == pytest.approx(0.5)


def test_eligibility_does_not_sort_by_name():
    y = np.array([2, 3, 1, 2, 3, 1, 1])
    idx = np.arange(7)
    assert list(mn.subset_per_id(y, idx, first=True)) == [0, 1, 2]
    assert list(mn.subset_per_id(y, idx, 3)) == [2, 5, 6]


def test_test_label_independence():
    d = {
        "name": np.array(["A", "B", "A", "C"]),
        "date": np.array([1, 1, 2, 2]),
        "sha": np.arange(4),
        "length": np.arange(8).reshape((4, 2)),
    }
    train = np.array([0, 1])
    test = np.array([2, 3])
    a, x = mn.fit(d, train, test, "length")
    d["name"][test] = ["B", "A"]
    b, y = mn.fit(d, train, test, "length")
    np.testing.assert_array_equal(a, b)
    np.testing.assert_allclose(x, y)
