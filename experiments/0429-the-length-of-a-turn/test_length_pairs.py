import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import length_scores as s  # isort: skip
import numpy as np

p = s.p
x = np.array(
    [
        [60000, 800, 3000, 2000, 4000, 1, 2],
        [80000, 1550, 3750, 2750, 5000, 0, 0],
        [120000, 800, 3000, 1000, 10000, 1, 0],
    ]
)


def test_inclusive_matching_and_order():
    i, j = p.pairs(x)
    assert i.tolist() == [1, 0, 1] and j.tolist() == [0, 2, 2]
    assert p.pairs(x, lag=749)[0].tolist() == [0]
    assert p.pairs(x, own=749)[1].tolist() == [2]
    a, b = p.pairs(x, unique=True)
    assert len(np.unique(np.r_[a, b])) == 2 and a.tolist() == [1] and b.tolist() == [0]


def test_response_windows_and_no_reply():
    w = p.outcomes(x, *p.pairs(x))
    np.testing.assert_equal(w[:, :, 0], [[0, 1], [1, 0], [0, 0]])
    np.testing.assert_equal(w[:, :, 1], [[1, 1], [1, 0], [1, 0]])
    assert w[1, 1, 2] == 10000
    t = x.copy()
    t[0, 4] = 2749
    r = p.outcomes(t, *p.pairs(t))
    assert np.isnan(r[0, :, -1]).all()
    assert not np.isnan(r[1, :, -1]).any()


def test_role_reversal_and_negatives():
    a = p.op.events([(1200, 1210), (1400, 1430)], 10)
    b = p.op.events([(1320, 1340), (1600, 1603)], 10)
    r = p.op.Record(1, 2, 1, p.op.session(a, b))
    assert p.reverse_family(p.reverse_family(r)) == r
    assert len(p.episodes(r).x) == 0
    assert p.episodes(p.reverse_family(r)).subject == 2


def test_randomized_episode_not_pair():
    e = p.Events(1, 1, x)
    matches = list(s.matched([e]))
    v = s.summarize(matches, 1)
    perm = s.permute(matches, 1000, 1)
    assert v["episodes"] == v["pairs"] == 3
    assert perm["observed"] == v["five"]["change"]
    assert abs(perm["mean"]) < 0.05
