import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paired_bonds as pb  # isort: skip

import numpy as np


def s(i, j, t, delays, files=None):
    return pb.ps.Series(
        "female",
        i,
        t,
        "tet",
        "mate" if i == j else "familiar",
        j,
        files or (str(j),),
        "A",
        1,
        1,
        float(len(delays)),
        {"full": np.array(delays)},
    )


def test_matching_removes_speaker_and_listener_offsets():
    rows = [
        s(i, j, 1, [100000 + i * 100000 + j * 300000 + int(i != j) * 25000])
        for i in range(2)
        for j in range(2)
    ]
    z = pb.square(*rows, "mean")
    assert z["margin"] == 25 and z["paired"] == 1 and z["by_speaker"] == 0.5 and z["by_listener"] == 0.5
    a = list(pb.groups(rows, "female"))
    assert len(a) == 1 and a[0][0] == (0, 1)
    rows[2] = s(1, 0, 1, [])
    assert pb.square(*rows, "mean")["paired"] == 0.5
    assert pb.measure(rows[2], "early") == 0


def test_four_records_required_and_identical_stimuli():
    import pytest

    rows = [s(i, j, 1, [250000]) for i in range(2) for j in range(2)]
    assert not list(pb.groups(rows[:3], "female"))
    rows[0] = s(0, 0, 1, [350000], files=("x",))
    with pytest.raises(AssertionError):
        list(pb.groups(rows, "female"))


def test_rank_and_tied_choices():
    assert np.array_equal(pb.rank([5, 2, 2]), [1, 0.25, 0.25])
    assert np.array_equal(pb.winners(pb.rank([2, 2, 1])), [0.5, 0.5, 0])
    assert np.array_equal(pb.winners(pb.rank([None, 2, 1])), [1 / 3] * 3)
    assert pb.measure(s(3, 3, 2, [99999, 100000, 500000, 500001]), "early") == 2
