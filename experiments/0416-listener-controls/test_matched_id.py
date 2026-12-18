import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import matched_id as m  # isort: skip

import numpy as np


def examples():
    return [np.array([125_000] * 5), np.array([775_000] * 5)]


def test_two_distinct_candidates_without_tie():
    p = examples()
    r = [{"main": v} for v in p]
    x = m.assignment(p, r)
    y = m.assignment(p[::-1], r)
    assert x["credit"] == 1 and y["credit"] == 0 and x["margin"] == -y["margin"]
    assert m.assignment(p, [r[0], r[0]])["credit"] == 0.5
    assert m.assignment([p[0], np.array([])], r)["credit"] == 0.5


def test_thin_same_size_and_all_ties():
    d = [{"main": v} for v in examples()]
    q = [m.l.Row(i, "random", i, r, 0) for i, r in enumerate(d)]
    assert m.thin(d, q, 3, 20)["wins"] == 1.0
    assert m.thin(d[::-1], q, 3, 20)["wins"] == 0.0
    assert m.thin(d[:1] * 2, q, 3, 20)["wins"] == 0.5


def test_rate_ties():
    v = [{"main": np.array([100_000 + i * 50000] * 8)} for i in range(10)]
    q = [m.l.Row(50, "yoked", 8, v[8], 0)]
    r = m.close_rivals(v, q, "number")
    assert r["max_rivals"] == 9 and r["wins"] == 1.0


def test_count_sampling_recovers_full_profile():
    rng = np.random.default_rng(416)
    v = rng.integers(1, 9, size=14)
    x = np.repeat(m.BINS[:-1], v)
    obs = m.draw(rng, v, sum(v), 1)
    np.testing.assert_allclose(obs[0], m.l.transform({"main": x}, "main"))
