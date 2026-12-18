import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sound_pairs as sp  # isort: skip

import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis


def test_pairwise_linear_predictions_match_svd():
    rng = np.random.default_rng(482)
    y = np.tile([0, 1], 30)
    voice = np.repeat(np.arange(6), 10)
    x = rng.normal(size=(60, 4)) + y[:, None] * 0.55
    z = sp.binary(x, y, voice)
    for s in range(6):
        k = s != voice
        pred = LinearDiscriminantAnalysis(priors=[0.5, 0.5]).fit(x[k], y[k]).predict(x[~k])
        assert np.array_equal(z[~k] > 0, pred)


def test_nearest_always_another_caller():
    y = np.tile([0, 1], 3)
    voice = np.repeat(np.arange(3), 2)
    x = np.arange(6)[:, None]
    d = sp.pools(x, y, voice, 1.0)
    assert d[0, 0].tolist() == [-4.0, -9.0]
    assert d[0, 1].tolist() == [-1.0, -4.0]


def test_caller_balance():
    voice = np.array([0, 0, 0, 1, 2, 3])
    y = np.array([0, 0, 0, 0, 1, 1])
    a, b = sp.summarize(y, np.array([[1.0, 1.0, 1.0, -1.0, 1.0, 1.0]]), voice)
    assert a[0] == 0.625 and b[0] == 0.75
