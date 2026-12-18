import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motion_scores as ms  # isort: skip

import numpy as np


def test_candidate_equivariance():
    x = np.random.default_rng(529).normal(size=(9, 6, 4, 5, 3))
    a = ms.geometry(x)
    p = [3, 0, 2, 1]
    b = ms.geometry(x[:, :, p] + [50, 23, -100])
    for key in a:
        assert np.allclose(a[key][:, p], b[key])


def test_static():
    x = np.ones((3, 6, 3, 5, 3))
    assert not ms.geometry(x)["moving"].any()
    assert not ms.geometry(x)["beak"].any()
    x[:, 1::2, 1, 0, 0] += 1
    assert np.all(ms.geometry(x)["beak"][:, 1] == 1)


def test_pairing():
    rows = [
        {"video_stem": "a" if i < 5 else "b", "event_onset_sec": t}
        for i, t in enumerate([5, 6, 3, 1, 2, 1])
    ]
    y = np.array([2, 1, 1, 0, 0, 0])
    pairs, s = ms.matching(rows, y)
    assert pairs.tolist() == [[3, 2], [4, 0]]
    assert s[5] == -1
    assert np.all(
        ms.hits(np.array([[0.0, 1.0, 1.0, -np.inf], [1.0, 0.0, 0.0, -np.inf]]), np.array([2, 2]))
        == [0.5, 0.0]
    )
