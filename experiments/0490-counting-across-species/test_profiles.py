import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import profiles as pr  # isort: skip

import numpy as np
import pytest


def test_independent_of_scale_and_order():
    rng = np.random.default_rng(13)
    m = rng.normal(size=(17, 15, 15))
    m = m + m.transpose(0, 2, 1)
    m[:, np.arange(15), np.arange(15)] = np.inf
    p = rng.permutation(15)
    x = pr.profile(m)
    assert x.shape == (len(m), 24)
    assert np.allclose(x, pr.profile(7 * m[:, p][:, :, p] - 2))
    assert np.all(pr.profile(np.where(np.isinf(m), np.inf, 1)) == 0)
    with pytest.raises(ValueError):
        pr.profile(np.zeros_like(m))


def test_balanced():
    assert np.allclose(pr.score(np.zeros(4)), 0.5)
    assert np.allclose(pr.score([-1, 1, -1, 1]), 0.5)
    assert np.allclose(pr.score([-2, -1, 1, 3]), 1)
    assert np.allclose(pr.score([1, 2, 3, 4]), [0.5, 0, 1, 1])


def test_equal_sites_and_dates():
    def group(site, n):
        return pr.Group(site, 1, 30, 5, {"m": np.column_stack([pr.labels(n), np.ones(n)])})

    groups = [group("A", 2), group("A", 4), group("B", 2)]
    assert np.allclose(pr.weights(groups, "m"), [0.125, 0.125] + [0.0625] * 4 + [0.25] * 2)
    fit = pr.learn(groups, "m")
    assert np.allclose(fit.center, [0.5, 1.0])
    assert np.allclose(pr.score(fit.predict(groups[0].X["m"])), 1.0)
