import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audience as a  # isort: skip

from itertools import product

import pytest


def row(attacker, victim, rate, high, size=10):
    return a.Attack(attacker, victim, rate, 0.25, size, int(high), int(not high))


def test_no_cross_role_overlap():
    x = row("A", "B", 5, 1)
    assert a.disjoint(x, row("D", "C", 2, 0))
    for roles in [("B", "C"), ("C", "A"), ("A", "D"), ("D", "B"), ("B", "A")]:
        assert not a.disjoint(x, row(*roles, 2, 0))
    assert len(a.components([("A", "B"), ("F", "G"), ("B", "C"), ("D", "C")])) == 2


def test_equal_dyads_inside_victim():
    rs = [row("A", "B", s, h) for s, h in [(6, 1), (7, 1), (4, 0)]]
    rs += [row("D", "B", 4, 1), row("D", "B", 7, 0), row("D", "C", 3, 1), row("D", "C", 3, 0, 15)]
    t = a.paired(rs)
    assert t["strata"] == 3 and t["comparisons"] == 4 and t["ties"] == 1
    assert t["raw"] == 0.625 and t["reference"]["score"] == 0.5
    assert a.paired(rs, caliper=2)["reference"]["n"] == 1
    assert a.paired(rs, field="rank")["ties"] == 4


def test_rate_threshold_class_balance():
    assert a.threshold([4, 5], [2, 3]) == 3.5
    assert a.threshold([2, 6], [1] * 10 + [3]) == 1.5
    with pytest.raises(ValueError):
        a.threshold([], [4])


def test_signs_match_brute_force():
    assert a.sign_reference([]) is None
    for scores in ([1], [1, 0], [0.5, 0.0, 1.0], [0.75, 0.625, 1, 1, 0.25]):
        n = sum(
            sum(t * (v - 0.5) for t, v in zip(signs, scores, strict=True))
            >= sum(scores) - 0.5 * len(scores)
            for signs in product([-1, 1], repeat=len(scores))
        )
        r = a.sign_reference(scores)
        assert (r["at_least"], r["orders"]) == (n, 2 ** len(scores))
