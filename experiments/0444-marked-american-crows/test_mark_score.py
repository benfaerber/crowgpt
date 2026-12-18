import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mark_score as m  # isort: skip

import numpy as np
import pytest


def example():
    return {
        k: np.array(v)
        for k, v in {
            "date": [1, 1, 1, 2, 2, 2, 2],
            "name": ["C", "B", "A", "A", "A", "B", "D"],
            "age": ["juvenile"] * 7,
            "label": ["beg"] * 7,
            "territory": ["u", "v", "v", "v", "v", "v", "v"],
            "sex": ["f"] * 7,
            "site": ["s"] * 7,
        }.items()
    }


def split():
    return m.Fold(
        np.arange(3),
        np.arange(3, 7),
        np.array(list("ABC")),
        np.array([[0.2, 0.1, 0.7], [0.4, 0.2, 0.4], [0.0, 0.1, 0.9], [0.0, 1.0, 0.0]]),
    )


def test_whole_blocks_use_labels_on_both_days():
    d = example()
    r = m.assess(d, [split()])
    assert r["rank"] == 1
    assert r["tied_first_all"] == 0.5
    assert r["cases"] == 2
    assert r["tested_files"] == 3
    # C has the top score on two calls, but is in a different territory.
    z = m.reference(d, "juvenile", [split()])
    assert z["assignments"] == 2 * 6 and z["rank"] == r["rank"] and z["p"] == 4 / 12
    d["site"][5] = "r"
    q = m.assess(d, [split()], "same_site")
    assert q["birds"] == 1 and q["rank"] == 1


def test_reassign_preserves_identity_order_and_separate_dates():
    d = example()
    roster = m.primary_set(d, np.arange(7))
    assert roster[1, "v", "f"] == ["A", "B"]
    z = m.draw(roster)
    for k, r in roster.items():
        assert z[k][0].tolist() == list(range(len(r)))
        assert all(np.array_equal(np.sort(a), z[k][0]) for a in z[k])


def test_tie_and_equal_weight_at_every_level():
    d = example()
    f = split()
    f.p[:] = 1 / 3
    assert m.assess(d, [f])["rank"] == 0.5
    assert m.reference(d, "juvenile", [f])["p"] == 1
    assert m.hierarchical({(1, 2): [0] * 5, (1, 3): [1], (2, 7): [1, 1]})[0] == 0.75
    with pytest.raises(ValueError):
        m.hierarchical({})


def test_excerpt_edges_and_no_history_leakage():
    n = m.ma.PATCH
    x = np.arange(n + 12)
    assert m.ma.fixed(x, 0)[-1] == n - 1 and m.ma.fixed(x, len(x))[0] == 12
    with pytest.raises(ValueError):
        m.ma.fixed(x[: n - 1], 0)
    d = example()
    with pytest.raises(AssertionError):
        m.run_fold(d, np.arange(2), np.array([2]), "voice")
    d["sha"] = np.array(["duplicate"] * 7)
    with pytest.raises(AssertionError):
        m.run_fold(d, np.arange(3), np.array([3]), "voice")
    assert np.array_equal(m.ma.gaps([]), np.zeros(4))
