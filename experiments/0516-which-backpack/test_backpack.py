import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backpack as bp  # isort: skip

import numpy as np


def test_flanks_as_in_crow_test():
    x = np.random.default_rng(1).normal(size=50)
    assert np.isclose(bp.tb.burst(np.exp(x))[25], bp.difference(x[None])[0])
    for k in (-10, -5, 6, 10):
        assert np.isclose(bp.tb.burst(np.exp(x))[25 + k], bp.difference(x[None], k)[0])


def test_pair_swaps_and_half_credit():
    assert bp.sign([1.0, 1.0, 0.5])["tail"] == 2
    assert bp.sign([0.4, 0.4, 0.4])["tail"] == 8
    assert bp.wins(np.array([1.0, 0.0, -1.0])).tolist() == [1, 0.5, 0]


def test_channel_selection():
    t = np.arange(4 * bp.SR) / bp.SR
    y = np.stack([0.002 * np.cos(2 * np.pi * t * f) for f in (1500, 1600, 1700)], 1)
    y[(t >= 1) & (t < 1.12), 0] *= 100
    y[(t >= 2) & (t < 2.12), 1] *= 100
    rows = np.array(
        [[0.1, 0.2, 1, 1, 1], [1.0, 1.12, 0, 1, 0], [2.0, 2.12, 1, 1, 1], [3.8, 3.9, 1, 1, 1]]
    )
    e = bp.events(y, rows, 2, [(700, 3200)])
    assert len(e["clean"]) == 2
    ans = bp.summarize(e, "700-3200", e["clean"])
    assert ans["pairs"]["score"] == 1
    assert ans["per_bird"] == 1


def test_scale_against_simulated_roundoff():
    x = np.random.default_rng(2).uniform(-0.5, 0.5, (bp.SR * 8 * 5, 3)) / 32768
    z = bp.floor(x)
    assert abs(np.median(z["median"]) - z["quantization_db"]) < 1
    assert not np.any(z["saturated"])
