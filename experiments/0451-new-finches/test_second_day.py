import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import second_day as sd  # isort: skip

import numpy as np
import pytest


def test_boundaries_and_equal_ties():
    u = np.array([99999, 100000, 150000, 800000, 800001, 1200000])
    assert sd.inside(u).tolist() == [100000, 150000, 800000]
    assert sd.profile(u, "median")[0] == 150000
    assert sd.profile(u, "count")[0] == 3 and sd.profile(u, "fraction")[0] == 0.5
    expected = np.array([4, 3, 1, *([0] * 9), 1, 3])
    assert np.allclose(sd.profile(u), np.sqrt(expected / expected.sum()))
    with pytest.raises(ValueError):
        sd.profile(u, "labels")
    ref = [sd.profile(u)] * 6
    empty = sd.profile(np.array([]))
    z = sd.li.score_matrix(sd.distance(ref, [empty]))
    assert np.all(z["top1"] == 1 / 6) and np.all(z["wins"] == 0.5)


def test_reassign_whole_pairs():
    z = sd.null(np.eye(6))
    assert len(z) == 720 and z[0] == 1 and (z == 1).sum() == 1
    s = sd.summarize({"male": z, "female": z})
    assert s["pooled"]["p"] == 1 / 720 and s["independent"]["p"] == 1 / 720**2


def trial(t, k, files, rel):
    return sd.ps.Series(
        "female", 0, t, k, rel, 0, tuple(files), "a", 1, 1, 3.0, {"full": np.array([123000])}
    )


def test_types_and_audio_are_disjoint():
    series = [
        trial(1, "stack", "x", "mate"),
        trial(1, "tet", "y", "familiar"),
        trial(2, "stack", "x", "familiar"),
    ]
    m = {k: (a, b) for k, a, b in sd.tables(series, "female")}
    a, b = m["stack"]
    assert a[0] == [series[1]] and b[0] == [series[2]]
    other = list(sd.tables(series, "female", enroll="mate"))
    assert all(q.relation == "mate" for _, a, _ in other for row in a for q in row)
    series.append(trial(2, "distance", "x", "mate"))
    with pytest.raises(AssertionError):
        list(sd.tables(series, "female"))
