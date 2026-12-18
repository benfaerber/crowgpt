import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cut_check as c  # isort: skip

import numpy as np


def test_unchanged_window():
    x = np.random.default_rng(3).uniform(size=150)
    for i in range(14, 135):
        assert abs(c.score(x, i) - c.tb.burst(x)[i]) < 1e-12


def test_center_permutation_preserves_identical_lengths_and_tags():
    a = np.zeros((3, 150))
    a[0, 40] = 1
    a[1, 50] = 1
    a[2, 50] = 1
    v = c.shuffle_centers(a, np.array([0.8, 1.0, 1.0]), np.array([1, 1, 2]), draws=9999)
    assert v["score"] == 1 and v["eligible"] == 1 and v["higher"] == 1 and v["diff"] == 0.25
    assert 4750 < v["tail"] < 5250
    v = c.shuffle_centers(a, np.ones(3), np.array([1, 1, 2]), 99)
    assert v["diff"] == 0 and v["eligible"] == 0 and v["tail"] == 100


def test_filter_original_and_quantized():
    t = np.arange(c.SR * 3) / c.SR
    y = 0.006 * np.cos(2 * np.pi * 17 * t) + 0.3 * np.sin(2 * np.pi * 789 * t)
    a = c.low(y)
    b = c.band(y)[::80]
    assert c.paired(a[100:500], b[100:500]) > 0.999
    z = c.versions(y)["linear"]
    assert np.max(z) <= 32767 / 32768 and np.min(z) >= -1
    # A hard boundary rings even .5 s into this abruptly cut test tone.
    assert c.magnitude(c.low(z)[100:500]) > 0.0001
    assert c.magnitude(c.padded(z)[100:500]) < 0.0001
    assert c.magnitude(c.low(z)[200:400]) < 0.0001


def test_omit_at_unit_then_weight_original_groups():
    q = c.omission(np.log([1, 2, 4, 8]), np.array([0, 0, 0, 1]), np.array([3, 3, 3, 4]))
    assert np.allclose(q["ratio"], [2, 8])
