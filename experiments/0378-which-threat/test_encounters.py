import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from encounters import calendar, np, permutation, sampled, summarize  # isort: skip

from check_duration import exact  # isort: skip


def toy():
    return {
        "year": np.array([1, 1, 1, 1, 1, 2, 2]),
        "date": np.array([1, 1, 1, 2, 3, 4, 5]),
        "party": np.array(["a", "a", "a", "b", "b", "a", "a"]),
        "class": np.array(list("hggghgh")),
    }


def test_grouping():
    d = toy()
    x = np.array([2.0, 2, 3, 5, 6, 4, 2])
    keep = np.ones(7, bool)
    q = summarize(d, "g", "h", keep, x)
    assert (q["wins"], q["ties"], q["contrasts"]) == (2, 1, 4)
    assert q["score"] == ((0.75 + 0) / 2 + 1) / 2
    w = np.array([[1] * 7, [1, 1, 1, 2, 0, 1, 1], [0, 0, 0, 3, 0, 1, 1]])
    values, complete = sampled(d, "g", "h", keep, x, w)
    np.testing.assert_allclose(values, [q["score"], 0.875, np.nan])
    assert np.array_equal(complete, [True, False, False])
    r = calendar(d, np.random.default_rng(378), 100)
    assert np.all(r[:, 0] == r[:, 2])
    assert np.all(r[:, 0] + r[:, 3] + r[:, 4] == 3)


def test_exact_and_drawn_nulls():
    counts, observed = exact([2, 3], [2])
    assert counts == {3: 2, 0: 1} and observed == 3
    q = permutation(
        toy(), "g", "h", np.ones(7, bool), np.array([2.0, 2, 3, 5, 6, 4, 2]), np.random.default_rng(9)
    )
    assert abs(q.mean() - 0.5) < 0.01 and q.max() < 1
