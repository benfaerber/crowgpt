import numpy as np
from match_calls import assign, check
from rooks import Group, Mark


def test_inclusive_tolerance_and_overlaps():
    marks = [
        Mark(100000, 200000, "a", False),
        Mark(201000, 304000, "b", False),
        Mark(501000, 801000, "a", False),
        Mark(1300000, 1400000, "a", True),
    ]
    test = [[0, 200000], [100000, 500000], [401000, 701000], [1300000, 1400000]]
    # The best start match owns the first reference, even though that
    # prevents the earlier proposed interval from matching any reference.
    assert list(assign(test, marks)) == [-1, 0, 2, -1]
    test[2][0] -= 1
    assert assign(test, marks)[2] == -1


def test_all_recordings_count():
    g = Group(("a", "b"), ("M", "F"), ((0, 1),))
    files = {
        "one": [Mark(0, 200000, "a", False), Mark(300000, 420000, "Inc", False)],
        "two": [Mark(0, 80000, "b", False)],
    }
    part = {
        "stem": np.array(["one"] * 3),
        "start": np.array([0, 300000, 900000]),
        "end": np.array([200000, 400000, 990000]),
    }
    result, ids, starts = check(g, files, part)
    assert list(ids) == [0, -1, -1] and list(starts) == [0, -1, -1]
    assert result["precision"] == 1 / 3 and result["recall"] == 0.5
    assert result["errors"] == {"unknown": 1, "no_overlap_with_annotation": 1}
