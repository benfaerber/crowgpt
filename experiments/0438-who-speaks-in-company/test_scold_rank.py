import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scold_rank as sr  # isort: skip

import pytest


def test_half_credit_and_firsts():
    s, b = sr.compare([0.5, 0.5, 0.75])
    assert list(s) == [0.75, 0.75, 0]
    assert list(b) == [0.5, 0.5, 0]


def test_top_small_change():
    ps = [{"top": i == 0, "sex": sex, "group": "A", "v": i} for sex in ["f", "m"] for i in range(3)]
    r = sr.choice(ps, "v")
    assert r["orders"] == 9 and r["at_least"] == 1 and r["score"] == 1
    assert sr.choice(ps, "v", -1)["score"] == 0


def test_same_date_drops_unobserved_peer():
    a = [
        {"C": i, "A": d, "I": x, "G": "yes" if i == "T" else "no", "H": "group"}
        for i, d, x in [("T", "1", 0), ("T", "2", 1), ("Y", "1", 0), ("X", "3", 1)]
    ]
    r = sr.paired_dates(a)
    assert r["n"] == 1 and r["wins"] == 0.5 and r["ties"] == 1
    assert r["comparisons"][0] == {"n": 0}


def test_separation_against_zeros():
    a = [
        {"A": str(i), "B": str(i), "C": "x", "D": "B", "E": "m", "G": "no", "H": "group", "I": 0}
        for i in range(7)
    ]
    a[3].update(H="separation", I=0.1)
    r = sr.profile(a[::-1])
    assert r["rank"] == 1 and r["prior"] == 3 and r["above_all"] and r["zero"] == 6
    a[3]["I"] = 0
    assert sr.profile(a)["rank"] == 0.5


def test_tied_onsets_and_missing_leader():
    rs = [{"I": v, "G": g} for v, g in [(0, "no"), (0, "yes"), (1, "no")]]
    r = sr.trial_order(rs, "I")
    assert r["first"] == 0.5 and r["tie"] and r["fraction"] == pytest.approx(0.75)
    assert "fraction" not in sr.trial_order(rs[:1], "I")
