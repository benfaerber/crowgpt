import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import concurrent_sound as cs  # isort: skip

import numpy as np


def test_every_frame_is_present_and_gain_invariant():
    x = np.random.default_rng(50).normal(size=46875)
    a = cs.spectrogram(x, 46875)
    b = cs.spectrogram(0.03 * x + 0.04, 46875)
    assert a.shape == (50, 50)
    np.testing.assert_allclose(cs.profile(a), cs.profile(b), atol=5e-6)


def test_signed_lag_and_normalizer():
    rng = np.random.default_rng(8)
    a = rng.normal(size=(100, 8))
    b = np.concatenate([rng.normal(size=(3, 8)), a[:-3]], axis=0)
    k, s = cs.corr(cs.encode(a), cs.encode(b), len(a), 17)
    assert k[np.argmax(s)] == 3
    for i, q in zip(k, s, strict=True):
        x, y = (a[:-i], b[i:]) if i > 0 else (a[-i:], b[: 100 + i])
        assert np.isclose(q, (x * y).sum() / np.sqrt(len(x)))


def test_secondary_does_not_reuse_same_fragment():
    rng = np.random.default_rng(8)
    a = [rng.normal(size=(2000, 3)) for _ in range(2)]
    b = [np.roll(x, 7, axis=0) for x in a]
    for t in ([3, 3.2, 4], [3, 3.2, 18]):
        q = cs.near_marks(a, b, np.array(t), np.array(t) + 0.16)
        assert q["maximum"]["lag"] == 7
        if max(t) < 10:
            assert q["repeat"] is None
        else:
            assert min(v["weak"] for v in q["repeat"]) > 0.99


def test_order_and_mark_support():
    a = np.array([[2.0, 0.3], [3.3, 0.6], [5.6, 0.2]])
    i, n = cs.mark_lag(a, a + [1.2, 0], 500, 100)
    assert abs((i - 400) / 50 - 1.2) <= 0.041 and n == 3
