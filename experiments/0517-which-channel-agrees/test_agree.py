import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agree as ag  # isort: skip

import numpy as np


def test_all_offsets_match_direct_pearson():
    rng = np.random.default_rng(3)
    a = rng.normal(size=(107, 2))
    b = rng.normal(size=(128, 4))
    z = ag.xcorr(a, b)
    assert z.shape == (2, 4, 22)
    for i, j, k in np.ndindex(z.shape):
        assert np.isclose(z[i, j, k], np.corrcoef(a[:, i], b[k : k + 107, j])[0, 1])


def test_offset_recovery_gain_and_inversion():
    rng = np.random.default_rng(4)
    a = rng.normal(size=(1000, 6))
    a[:, 2:] = -np.roll(a[:, 1], 7)[:, None] * 0.034 + 1.3
    r, w = ag.scan(a, 100, 400, radius=0.01, sr=1000)
    assert np.all(w[1] == 7) and np.allclose(r[1], 1)
    assert np.all(r[0] < 0.3)
    rr, ww = ag.scan(a, 700, 960, offset=0.6, radius=0.01, sr=1000)
    assert np.all(rr < 0.3) and abs(ww).max() <= 10


def test_empty_or_silent():
    x = np.zeros((60, 2))
    assert not ag.xcorr(x, x).any()
    assert ag.summary(x, x, np.zeros(60, bool)) == {"n": 0}
