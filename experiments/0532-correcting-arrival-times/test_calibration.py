import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import array_fit as cal  # isort: skip

import numpy as np


def test_offset_sign():
    z = np.array([0.0, -5.0, 4.0, 7.0, 11.0])
    q = cal.G @ z
    data = np.zeros((3, 10, 257))
    data[:, np.arange(10), 128 + q.astype(int)] = 1.0
    assert np.allclose(cal.offsets(data, np.zeros((3, 10))), z)


def test_derivative():
    g = np.random.default_rng(532)
    c = g.normal(size=(60, 10, 257))
    t = g.uniform(-55.0, 55.0, (60, 10))
    _vals, d = cal.cds(c, t)
    step = 1.0e-6
    num = (cal.cds(c, t + step)[0] - cal.cds(c, t - step)[0]) / (2 * step)
    assert np.allclose(num, d, atol=1.0e-6)
    assert np.allclose(cal.cds(c, np.round(t))[0], cal.tr.lookup(c, np.round(t)[:, None, :])[:, 0])


def test_recover_clocks():
    p = np.random.default_rng(533).normal([600, -1270, 410], [220, 130, 100], size=(30, 3))
    z = np.array([0.0, -2.0, 7.0, 2.0, -4.0])
    lag = cal.loc(p, cal.M, z)
    c = np.exp(-0.5 * ((np.arange(-128, 129) - lag[:, :, None]) / 1.3) ** 2)
    m, w, h = cal.estimate(c, p, np.zeros(5), "clock")
    assert np.allclose(m, cal.M) and np.allclose(w, z, atol=0.1)
    assert len(h) == 4
