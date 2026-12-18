import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tag_clock as tc  # isort: skip

import numpy as np


def test_fractional_frames():
    x = np.ones(46875 * 2)
    q = tc.rms(x, 46875)
    assert len(q) == 100 and np.allclose(q, 1)


def test_all_offsets_against_direct_calculation():
    r = np.random.default_rng(508)
    for n, m in ((110, 100), (22, 130)):
        x = r.normal(size=n)
        y = r.normal(size=m)
        mask = np.arange(n) % 3 != 2
        lags, v = tc.masked_correlation(x, y, mask, 8)
        assert lags[0] == 8 - n and lags[-1] == m - 8
        np.testing.assert_allclose(v, [tc.at(x, y, i, mask) for i in lags], atol=1.0e-11)


def test_lag_sign_with_subset_and_refinement():
    r = np.random.default_rng(1)
    x = r.normal(size=15000)
    y = np.r_[r.normal(size=27), x, r.normal(size=18)]
    f = tc.precise(x, y, 0.4, 0, 300)
    assert f["seconds"] == 0.54 and f["score"] > 0.999
    g = tc.precise(y, x, -0.6, 0, 300)
    assert g["seconds"] == -0.54


def test_a_high_match_only_in_training_or_one_half_fails():
    b = {"train": 0.68, "test": 0.30, "halves": [0.5, 0.6]}
    t = [b, {"train": 0.4}, {"train": 0.2, "movement": 2, "test": 0.1, "seconds": 0}]
    assert not tc.rank(t)["passes"]
    b["test"] = 0.52
    assert tc.rank(t)["passes"]
    b["halves"] = [None, 0.51]
    assert not tc.rank(t)["passes"]
