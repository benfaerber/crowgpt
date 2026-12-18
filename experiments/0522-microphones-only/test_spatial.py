import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spatial as sp  # isort: skip

import numpy as np


def test_one_and_two_sources():
    r = np.random.default_rng(522)
    z = r.normal(size=(4096, 1))
    x = z * [1.0, 1.0, 2.0, -1.0]
    a = sp.measures(x, 24414, 512)
    y = x + r.normal(size=z.shape) * [-1.0, 0.0, 1.0, 1.0]
    b = sp.measures(y, 24414, 512)
    assert abs(a["residual"]) < 1.0e-12
    assert 0.22 < b["residual"] < 0.49


def test_unchanged_scaling():
    x = np.random.default_rng(522).normal(size=(1200, 4))
    for n in [256, 512]:
        a = sp.measures(x, 24414, n)["residual"]
        b = sp.measures(70 * x[:, ::-1] + 5, 24414, n)["residual"]
        assert abs(a - b) < 1.0e-12


def test_boundary():
    x = np.random.default_rng(522).normal(size=(768, 4))
    q = sp.score([(x, x, 24414, 0, 1, 0.5), (x, x[:-1], 24414, 1, 2, 0.1)])
    assert q["omitted"] == q["all"]["n"] == 1
    assert q["all"]["residual"]["hits"] == 0.5
    assert q["short_overlap"]["n"] == 0
