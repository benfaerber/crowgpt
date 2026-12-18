import numpy as np
from classify import multi
from double import selected
from paired_voice import counts, shared
from rooks import Group, Mark

G = Group(tuple("ABC"), tuple("FMM"), ((0, 1),))


def test_shared_ambiguity_and_preference():
    part = {
        "names": np.array([[0, 1], [0, 2]]),
        "stem": np.array(["20200202x"] * 2),
        "mic": np.array([0, 1]),
    }
    p = np.array([[0.1, 0.85, 0.05], [0.15, 0.65, 0.2]])
    forecast = {"voice": p}
    out = shared(G, part, forecast)
    assert out["voice"] == 1
    assert shared(G, part, forecast, "same_mic")["comparisons"] == 0
    assert shared(G, part, {"voice": np.repeat(p[0:1], 2, axis=0)})["voice"] == 0.5
    assert shared(G, part, {"voice": p[::-1]})["voice"] == 0
    np.testing.assert_array_equal(counts(p, part["names"]), [2, 1])


def test_views_use_only_real_channels():
    t = np.arange(24).reshape(2, 4, 3, 1)
    data = {
        "start": np.array([1, 2]),
        "date": np.array([0, 0]),
        "channels": np.array([2, 4]),
        "multi_ear": t,
        "multi_spectrum": t,
    }
    view, i, m, v = multi(data)
    assert len(i) == 18
    assert max(m[i == 0]) == 1
    np.testing.assert_array_equal(view["ear"], t[i, m, v])


def test_guard_over_repeated_marks():
    begin = Mark(100000, 1610000, "Inc", False)
    group = Mark(1500000, 2200000, "Pls", False, "", "A,_B")
    assert not list(selected("stem", [begin, group], G, 3000000))
    labels = list(selected("stem", [group], G, 3000000))
    assert len(labels) == 1 and labels[0].names == (0, 1)
    assert labels[0].quiet + 160000 <= group.start - 300000
