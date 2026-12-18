import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import repertory as rp  # isort: skip

import numpy as np
import pytest


def test_bar_excludes_color_scale_and_neighbors():
    a = np.full((200, 400, 4), 255, dtype=np.uint8)
    a[24, 50:299, :3] = 0
    a[24, 314:321, :3] = 0
    a[29, 170:179, :2] = 60
    a[29, 74:125, :2] = 130
    assert np.allclose(rp.bounds(a), [120 * 3 / 248, 128 * 3 / 248])
    a[29, 179, :2] = 60
    with pytest.raises(AssertionError):
        rp.bounds(a)


def test_full_scan_against_direct_pearson():
    a = np.random.default_rng(4).normal(size=(7, 212))
    a[1, 0:173] = 0.2 * a[5, 39:] + 3
    pairs = rp.pair_scan(a, minimum=85)
    assert pairs[0][:3] == (1, 5, -39)
    assert len(pairs) == 21
    for i, j, lag, value in pairs:
        k, q, x, y = rp.waveform(a[i], a[j], 85)
        assert lag == k and np.isclose(value, q)
        assert np.isclose(q, np.corrcoef(x, y)[0, 1])


def test_band_pearson_centered_per_column():
    x = np.random.default_rng(1).normal(size=(79, 5))
    y = 0.23 * x[3:30] + np.arange(5)
    z = np.random.default_rng(5).normal(size=(27, 5))
    (est, r), (to, q) = rp.match_spectra(x, [y, z])
    assert est == 0.03 and np.isclose(r, 1)

    def unit(x):
        a = x - x.mean(0)
        return a / np.linalg.norm(a)

    scores = [np.sum(unit(x[k : k + 27]) * unit(z)) for k in range(53)]
    assert to == np.argmax(scores) / 100
    assert np.isclose(q, max(scores))


def test_null_ties_and_weighting():
    z = np.repeat(np.array([1.0, 2.0, 3.0])[:, None], 17, axis=1)
    k = rp.level_test(z, np.array([1, 2, 2]), 98)
    assert k["tail"] == k["draws"] and k["rank"] == 0.5
    assert k["weighted"] == 2 and k["mean"] == 1.75
    w = np.ones((3, 150))
    w[:, 73:80] = 2
    v = rp.compare(w, np.full(3, 1.5))
    assert np.allclose(v[:, 8], np.log(2))
