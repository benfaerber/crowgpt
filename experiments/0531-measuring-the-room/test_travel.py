import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import travel as tr  # isort: skip

import numpy as np


def test_inferred_sign():
    base = np.random.default_rng(531).normal(size=2200)
    t = np.array([11, 25, 18, 4, 31])
    x = np.stack([np.pad(base, (v, 36 - v)) for v in t], axis=1)
    cc = tr.space(x)
    for key in ("all", "wide", "voice"):
        assert np.array_equal(cc[key].argmax(-1) - tr.LAG, t[tr.PI] - t[tr.PJ])


def test_interpolation():
    cc = np.tile(np.arange(2 * tr.LAG + 1) - tr.LAG, (1, 10, 1))
    t = np.linspace(-100, 90, 20).reshape(1, 2, 10)
    assert np.allclose(tr.lookup(cc, t), t)
    assert np.allclose(tr.lookup(cc, t, 2), t + 2)
    assert tr.delays(np.zeros((8, 3))).shape == (8, 10)


def test_three_candidates():
    v = {"valid": np.array([[1, 1, 1, 0]], bool), "labels": np.array([2])}
    assert tr.wins(v, np.array([[1.0, 0, 1.0, 10.0]])).tolist() == [0.5]
