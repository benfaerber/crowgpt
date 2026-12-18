import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import link_margin as lm  # isort: skip

from itertools import permutations
from math import factorial

import numpy as np


def test_all_lost_directed_links():
    rng = np.random.default_rng(484)
    for n in range(2, 8):
        m = rng.random((n, n))
        x = lm.fe.center(m)
        p = np.array(lm.fe.decode(m)["order"])
        v, alt, total = lm.alternatives(x, p)
        assert total == factorial(n)
        orders = list(permutations(range(n)))
        scores = [lm.fe.score(x, q) for q in orders]
        for i in range(n - 1):
            ids = [j for j, q in enumerate(orders) if q.index(p[i + 1]) != q.index(p[i]) + 1]
            k = max(ids, key=lambda j: scores[j])
            assert np.isclose(v[i], scores[k])
            assert tuple(alt[i]) == orders[k]


def test_equal_rates_not_treated_as_certain():
    r = lm.individual(np.full((6, 6), 0.7))
    assert np.allclose(r["dif"], 0)
    assert np.array_equal(lm.order(r["dif"]), np.arange(5))
    assert lm.compare(r["dif"], np.arange(5) > 2) == 0.5


def test_rank_and_tail():
    rows = [{"correct": [True, False] * 5, "test": [1, 0] * 5}] * 12
    s = lm.summary(rows, "test")
    assert s["mean_auc"] == 1 and s["top_four"] == 48
    assert np.isclose(s["expected"], 24)
    assert np.isclose(s["tail"] / (1 / 42) ** 12, 1)
