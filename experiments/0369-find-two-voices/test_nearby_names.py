from nearby_names import annotation_sets, reason
from pair_metrics import Proposal
from rooks import Group, Mark


def test_support_requires_overlap_and_known_names():
    g = Group(("A", "B", "C"), ("M", "F", "M"), ())
    guess = Proposal("test", 0, 400000, (0, 1), False, 0.9, True)
    marks = [
        Mark(350000, 500000, "A", False),
        Mark(100000, 300000, "Pls", False, comment="A, B?"),
        Mark(120000, 480000, "B", False),
    ]
    assert annotation_sets(guess, marks, g) == [{1}]
    assert reason([{1}], guess.names) == "only_one"
    assert reason([{1}, {0}], guess.names) == "separate_singles"
    assert reason([{1}, {0, 2}], guess.names) == "several_marks"
    assert reason([{0, 1, 2}], guess.names) == "group_larger"
    assert reason([{0, 1, 2}, {0, 1}], guess.names) == "group_two"
    assert reason([], guess.names) == "neither"
