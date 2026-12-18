import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dehistory as dh  # isort: skip

import numpy as np
from scipy.special import logit


def test_row_totals_preserved_without_touching_target():
    n = np.array([[10, 10, 20], [12, 9, 9]])
    w = np.array([[8, 2, 8], [6, 7, 9]])
    mu = np.array([[2.0, 1.0, 0.0], [0.0, 1.0, -1.0]])
    f = dh.rebalance(mu, n, w, np.array([0, 2]))
    assert f[0, 0] == 8 and f[1, 2] == 9
    assert np.allclose(w.sum(1), f.sum(1)) and np.all(f > 0) and np.all(f <= n)
    assert np.isclose(logit(f[0, 1] / 10) - logit(f[0, 2] / 20), 1.0)


def test_competing_partitions_count():
    g = dh.le.mc.GROUPS
    d = (g[:, None] != g[None, :]).astype(float)
    r = dh.family(d)
    assert r["maps"] == 1260 and r["rank"] == 1 and r["at_least"] == 1


def test_median_ties():
    r = dh.family(np.zeros((11, 11)))
    assert r["same"] == r["at_least"] == 1260 and r["rank"] == 0.5
