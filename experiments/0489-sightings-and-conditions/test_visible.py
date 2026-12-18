import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import visible as vi  # isort: skip

from itertools import product

import numpy as np


def test_conditional_sampler_has_enumeration_mean_and_tail():
    groups = np.array([0, 0, 0, 1, 1, 1, 2, 2, 2])
    y = np.array([1, 1, 0, 0, 1, 0, 0, 0, 0])
    control = np.array([0, 1, 1, 1, 0, 0, 0, 1, 0])
    z = np.stack([np.linspace(0, 1, len(y)), y.astype(float)], axis=1)
    tables = np.array(list(product((0, 1), repeat=len(y))))
    k = np.stack([groups == 0, groups == 1, groups == 2, control])
    tables = tables[(tables @ k.T == k @ y).all(1)]
    true = tables @ z
    r = vi.simulate(groups, y, control, z, np.random.default_rng(5))
    assert len(tables) == r["assignments"]
    assert np.allclose(r["expected"], true.mean(0), atol=0.01)
    assert np.allclose(r["tail"], np.mean(true >= y @ z - 1.0e-9, axis=0), atol=0.01)


def test_conditioning_on_response_totals():
    g = np.array([0, 0, 1, 1, 2, 2, 3, 3])
    y = np.array([1, 1, 0, 1, 0, 1, 1, 0])
    x = np.ones((len(y), 1))
    z = y.copy()
    res = vi.gain(g, y, x, z, g)
    assert res["before"] == res["null"] == 3
    assert res["positive"] == 3 and res["after"] < 1.5


def test_predictions_exclude_test_response():
    g = np.repeat(np.arange(4), 2)
    y = np.tile([0, 1], 4)
    z = y.copy().reshape(-1, 1)
    s = vi.predict(g, y, z, g)
    y[:2] = [1, 0]
    t = vi.predict(g, y, z, g)
    assert s[0]["weights"] == t[0]["weights"]
    assert s[1]["weights"] != t[1]["weights"]
    assert np.isclose(s[0]["p"][0] + t[0]["p"][0], 1)
