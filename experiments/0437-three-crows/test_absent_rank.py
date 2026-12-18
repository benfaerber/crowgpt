import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import absent_rank as ar  # isort: skip


def test_only_members_in_both_sessions():
    data = {
        ("A", "month", 1, p, i, j): (1 if j in ar.RANKS else 1000)
        for p in ar.PHASES
        for i in (2, 3, 4, 5)
        for j in (2, 3, 4, 5)
    }
    assert ar.timeline(data, ("A", "month"), 1, network=True) == [[2, 2, 2]] * 3
    assert ar.RANKS == (2, 4, 5)


def test_comparison_uses_pre_only_and_ties_split():
    s = [[3, 4, 5], [9, 2, 3], [20, 5, 4]]
    assert ar.score(s) == 2
    assert ar.score(s, ranks=(4, 5)) == -4
    assert ar.maximum_change(s) == [2]
    assert ar.reference([1, 0, -1], ["a", "b", "c"])["correct"] == 1.5


def test_exact_paired_and_whole_flock_flips():
    values = [1, 2, 3, 4, 5]
    assert ar.reference(values, ar.MATCH)["p"] == 1 / 32
    assert ar.reference(values, list("AABBB"))["p"] == 1 / 4


def test_structural_zeros():
    assert not ar.direction(2, 2, "dom to sub")
    assert not ar.direction(2, 4, "sub to dom")
    assert ar.direction(2, 4, "dom to sub") and ar.direction(5, 4, "sub to dom")
