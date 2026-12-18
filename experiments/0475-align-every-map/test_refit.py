import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refit as rf  # isort: skip

from itertools import permutations

import numpy as np
from scipy.spatial import procrustes
from scipy.stats import spearmanr


def test_all_permutations_refit_like_library():
    rng = np.random.default_rng(475)
    x, y = map(rf.normalize, rng.normal(size=(2, 5, 2)))
    ps = np.array(list(permutations(range(5))))
    expected = [procrustes(x, y[p])[2] for p in ps]
    scores = rf.score_orders(x, y, ps)
    assert np.allclose(scores, 1 - np.array(expected))
    a = rf.mc.cdist(x, x)
    b = rf.mc.cdist(y, y)
    t = rf.exact(x, y, a, b)
    assert t["orders"] == 120 and t["counts"][1] == sum(d <= expected[0] + 1.0e-12 for d in expected)
    u = np.triu_indices(5, 1)
    rho = [spearmanr(a[u], b[np.ix_(p, p)][u]).statistic for p in ps]
    assert t["counts"][2] == sum(d >= rho[0] - 1.0e-12 for d in rho)
    assert np.isclose(t["spearman"], rho[0])


def test_perfect_transformation_and_unknown_order():
    x = np.array([[0, 0], [1, 0], [0, 3], [2, 2], [0, 1.1]])
    a = rf.mc.cdist(x, x)
    y = rf.normalize(5 * x[:, ::-1] + 10)
    t = rf.exact(rf.normalize(x), y, a, a)
    assert t["counts"] == [1, 1, 1] and t["disparity"] < 1.0e-20
    p = np.array([1, 3, 4, 0, 2])
    s = rf.exact(rf.normalize(x), y[p], a, a[np.ix_(p, p)])
    assert s["counts"][1] > 1 and np.isclose(s["mean_refit"], t["mean_refit"])
