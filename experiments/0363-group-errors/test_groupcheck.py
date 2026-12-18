import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from groupcheck import align, analyze_file  # isort: skip
import numpy as np
from rooks import Group, Mark


def test_if_half_overlap_is_ambiguous_exclude():
    marks = [Mark(t, t + 100, "Pls", False) for t in (0, 100)]
    assert align(50, 150, marks) is None
    assert align(51, 151, marks) == 1
    assert align(151, 251, marks) is None


def test_reused_group_permuted_as_whole():
    g = Group(("A", "B", "C"), ("Male",) * 3, ())
    marks = [Mark(0, 100, "Pls", False, comment="A, B"), Mark(100, 200, "Pls", False, comment="A, C")]
    guesses = [[(10, 40, -1, 1), (50, 90, -1, 0)]] * 2
    row, s = analyze_file(g, marks, guesses, False, np.random.default_rng(10), 999)
    assert row["same_both"] == 2 and row["distinct_groups"] == 1
    assert np.isin(s, [0, 2]).all()
    assert abs(s[1:].mean() - 1) < 0.1


def test_wrong_solo_cannot_be_rescued_by_a_group():
    g = Group(("A", "B", "C"), ("Male",) * 3, ())
    marks = [Mark(0, 100, "Pls", False, comment="A,B,C")]
    guesses = [[(20, 60, -1, 0), (150, 200, 0, 1)]]
    row, s = analyze_file(g, marks, guesses, False, np.random.default_rng(20), 100)
    assert not row["eligible"]
    row, s = analyze_file(g, marks, guesses, True, np.random.default_rng(20), 100)
    assert row["solo_group"] == 1 and not s.any()
