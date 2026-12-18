import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import same_slot as v  # isort: skip

from types import SimpleNamespace

import numpy as np


def test_negative_time_and_next_slot():
    p = np.zeros(20, bool)
    p[6] = True
    x = {
        "pred": p,
        "time": np.arange(20) * 500000,
        "piece": np.zeros(20, int),
        "score": np.ones(20, bool),
        "support": np.ones(20),
        "error": np.ones(20) * 2,
        "detections": np.zeros(20, int),
    }
    i, c = v.eligible(x, 0.5)
    assert i.tolist() == [4, 6, *range(11, 19)]
    assert not c[i == 6].item() and c[i == 4].item()
    x["score"][5] = False
    assert v.eligible(x, 0.5)[0].tolist() == list(range(11, 19))


def test_align_once_and_keep_missing_separate():
    x = np.random.default_rng(418).random(2000) < 0.15

    def r(k, a):
        return SimpleNamespace(index=k, slots=a, step=0.5)

    runs = [r(0, x), r(1, x)]
    b = [r(0, x[30:])]
    match = v.alignment(runs, b)
    assert sum(len(z[2]) for z in match) == 1970
    i, j, u, w = match[0]
    assert np.all(u == w + 30)
    ca, cb = v.allocate(runs), v.allocate(b)
    ca[i].sound[u[:2]] = 1
    cb[j].sound[w[:3]] = 1
    ca[i].sound[u[2]] = 0
    ca[i].delay[u[:2]] = [310000, 280000]
    cb[j].delay[w[1]] = 260000
    o = v.combine((2001, 2002), (1, 2), match, ca, cb)
    assert o.common == 3 and o.agreement == 2 and o.joint.tolist() == [False, True]


def test_repeated_bird_permutation():
    groups = [[0, 3], [1], [2, 4, 5]]
    mat = v.restricted(groups, 6)
    assert len(np.unique(mat, axis=0)) == 12
    assert np.all(mat[:, 1] == 1)
    for i in groups:
        np.testing.assert_equal(np.sort(mat[:, i], axis=1), np.tile(i, (len(mat), 1)))


def test_no_joint_answer():
    t = v.Pair(
        (1, 2), (1, 2), 1, 1, 1, np.array([200000]), np.array([-1]), np.array([True]), np.array([True])
    )
    assert v.evaluate(t, [], None, minimum=1) is None
