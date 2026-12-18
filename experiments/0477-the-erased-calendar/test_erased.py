import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import erased as ec  # isort: skip

from itertools import permutations

import numpy as np


def test_enumeration_and_chance():
    rng = np.random.default_rng(477)
    for n in range(2, 7):
        r = rng.random((n, n))
        p = np.array(list(permutations(range(n))))
        x = ec.fe.center(r)
        s = np.array([ec.fe.score(x, v) for v in p])
        t = ec.fe.decode(r)
        assert np.isclose(t["score"], s.max())
        assert t["examined"] == len(p)
        m = ec.assess((r, 0.5), t, np.arange(n))
        assert m["above"] == int((s > s[0] + 1.0e-12).sum())
        hits = (np.diff(p, axis=1) == 1).sum(1)
        assert np.allclose(np.bincount(hits) / len(p), ec.fe.adjacency(n))
        pairs = np.triu(p[:, :, None] < p[:, None, :], 1).sum((1, 2))
        assert np.allclose(np.bincount(pairs) / len(p), ec.fe.concordance(n))


def test_unchanged_by_diagonal_and_input_order():
    x = np.random.default_rng(102).random((6, 6))
    p = np.array([4, 3, 0, 5, 2, 1])
    t = ec.fe.decode(x)
    np.fill_diagonal(x, np.nan)
    u = ec.fe.decode(x[np.ix_(p, p)])
    assert u["ties"] == t["ties"] == 1 and p[u["order"]].tolist() == t["order"]


def test_only_fraction_enters():
    a = {
        "bird": np.zeros(3, int),
        "goal": np.array([1, 1, 1]),
        "call": np.array([0, 0, 1]),
        "keep": np.ones(3, bool),
        "last": np.ones(3, bool),
        "day": np.ones(3, int),
        "peck": np.array([1, 0, 0]),
    }
    z = ec.rates(a)
    b = {k: np.repeat(v, 3) for k, v in a.items()}
    b["day"] = np.arange(9)
    assert np.allclose(z, ec.rates(b), equal_nan=True)
    assert z[0, 1, 0] == 0.5 and np.isnan(z[0, 1, 1])


def test_flat():
    t = ec.fe.decode(np.full((5, 5), 0.5))
    assert t["ties"] == 120 and t["score"] == 0
