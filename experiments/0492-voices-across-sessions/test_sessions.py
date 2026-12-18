import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sessions as ss  # isort: skip

import numpy as np


def test_constrained_graph():
    for k, (a, b) in ss.K.items():
        g = ss.dated(k)
        assert g.count == (25200 if k == 3 else 113400)
        s = np.random.default_rng(9).normal(size=(37, 105))
        z, w = ss.pt.best(s, g)
        _, v = ss.pt.best(s, ss.pt.graph(a + b))
        assert np.all(w[:, 0] <= v[:, 0] + 1e-10)
        assert np.all((z[:, : k * a, None] == np.arange(k)).sum(1) == a)
        assert np.all((z[:, k * a :, None] == np.arange(k)).sum(1) == b)


def test_matching_day_orders():
    for k, (a, b) in ss.K.items():
        left = np.arange(4 * k).reshape(k, 4)
        ix, y = ss.examples(left, left + 4 * k, k, np.random.default_rng(123), n=43)
        assert np.all(y == (ix // 4) % k)
        d = (y[:, :, None] != y[:, None, :]).astype(float)
        matches = ss.bundle_scores(d, y, k)
        assert np.all(matches[:, 0] == 1)
        z = y.copy()
        z[:, k * a :] = (z[:, k * a :] + 1) % k
        sims = ss.pt.normalize(d)
        sol, val = ss.pt.best(sims, ss.dated(k))
        overall, top, both = ss.summarize(sol, y, sims, val, k, matches)
        assert overall[0] == top[0] == 1.0
        probs = ss.reassigned(z, y, k, both)
        assert probs[0] == 0 and probs.max() == 1
        probs = ss.reassigned(sol, y, k, both)
        assert probs[0] == 1 and probs.sum() == 1
        assert np.allclose(ss.bundle_scores(d * 0, y, k), 1 / ss.factorial(k))
