import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nest_marks as nm  # isort: skip


def test_match_uses_times_even_when_name_disagrees():
    n = nm.Nest("20200315", "x", 200, 300, 0)
    events = [nm.ro.Mark(180, 292, "x", False), nm.ro.Mark(199, 300, "y", False)]
    assert nm.join(n, events) == 1
    assert nm.overlapping(n, events) == [0, 1]
    assert n.cohort == 2020


def test_strict_min_overlap_and_no_guess():
    n = nm.Nest("20220315", "x", 100, 300, 0)
    assert nm.join(n, [nm.ro.Mark(210, 300, "x", False)]) is None
    assert nm.join(n, [nm.ro.Mark(209, 301, "x", False)]) == 0
    assert n.cohort == 2022


def test_crosswalk_of_two_seasons():
    assert nm.Nest("20210505", "x", 100, 300, 1).cohort == 2020
