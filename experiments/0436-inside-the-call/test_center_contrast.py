import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import center_contrast as ct  # isort: skip

import numpy as np
from sklearn.linear_model import LogisticRegression

cc = ct.cc


def test_curves_and_gain_invariance():
    a = np.sin(np.pi * 2 * 500 * np.arange(7680) / 48000)
    x = cc.curves(a)
    assert x.shape == (33, 10)
    assert np.median(x[:, 1]) > 0.98
    assert np.median(np.exp(x[:, 0])) > 150
    np.testing.assert_allclose(x, cc.curves(-3 * a + 1), atol=5e-6)
    assert cc.center(a[:-1]) is None
    assert np.isfinite(cc.texture(np.zeros(7680))).all()


def test_assignment_prefers_cardinality_then_quality():
    c = ct.nc.Cell("b", 1, np.arange(2), np.arange(2, 4))
    d = {
        "end": np.array([0, 5, 2, -4]),
        "start": np.zeros(4),
        "received": np.ones(4),
        "mic": np.zeros(4),
    }
    all_pairs = ct.match_set(d, c, dt=5)
    assert len(all_pairs) == 3
    np.testing.assert_array_equal(ct.match_set(d, c, dt=5, unique=True), [[0, 3], [1, 2]])
    d["mic"][3] = 1
    np.testing.assert_array_equal(ct.match_set(d, c, dt=5, unique=True), [[0, 2]])


def test_regularization_and_weights_agree_with_explicit_flips():
    x = np.array([[1.0, 0.5], [-1, -0.2], [0.1, 0.4]])
    w = np.array([1.0, 2.0, 1.0])
    sign = np.array([1, 1, -1])
    actual = ct.fit(x, w, sign)
    design = np.vstack([x * sign[:, None], -x * sign[:, None]])
    ref = LogisticRegression(C=10, fit_intercept=False, tol=1e-10, max_iter=500)
    ref.fit(design, np.repeat([1, 0], 3), sample_weight=np.tile(0.5 * w, 2))
    np.testing.assert_allclose(ref.coef_[0], actual, atol=1e-5)
    np.testing.assert_allclose(ct.fit(x, w, -sign), -actual, atol=1e-5)
