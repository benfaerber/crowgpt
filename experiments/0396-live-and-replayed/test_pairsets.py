import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pairsets as ps  # isort: skip
import numpy as np


def test_maximum_matching_numeric_session_breaks_ties():
    live = {1: ("a", "b"), 2: ("a", "c"), 3: ("b", "d"), 4: ("c", "a")}
    assert ps.disjoint(live) == (2, 3)
    assert ps.disjoint(live, {"c"}) == (2,)
    assert ps.disjoint(live, {"z"}) == ()
    live[5] = ("c", "d")
    assert ps.disjoint(live) == (1, 5)


def test_paired_sessions_and_repeated_focals():
    live = {1: ("a", "b"), 2: ("b", "c")}
    replay = {7: "a", 8: "a", 9: "b", 10: "x"}
    score = {1: 10, 2: 8, 7: 2, 8: 4, 9: 10, 10: 0}
    z = ps.pair_test(live, replay, score)
    assert z["all"]["differences"] == [7, -1]
    assert z["separate"]["differences"] == [7]
    assert z["all"]["p"] == 0.5
    assert ps.signs([1] * 6)["p"] == 1 / 64
    assert ps.signs([0] * 4)["p"] == 1
    assert ps.pair_test(live, {}, score)["separate"] == {"n": 0}
    np.testing.assert_equal(ps.leave_vertex(live, score)["range"], [8, 10])
