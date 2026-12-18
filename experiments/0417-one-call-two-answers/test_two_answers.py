import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import two_answers as a  # isort: skip

import numpy as np
import pytest


def test_all_ordered_decisions():
    prob = np.array([[0.8, 0.2], [0.3, 0.7], [0.6, 0.4]])
    x = np.array([100000, 450000, 500000, 800000, 449999])
    y = np.array([800000, 200000, 500000, 800000, 450000])
    z, l, r = a.choose(x, y, prob)
    assert z[0, 1].tolist() == [1.0, 0.0, 0.5, 0.5, 1.0]
    np.testing.assert_equal(z + z.transpose(1, 0, 2), 1)
    assert l[0, 1, 0] == r[0, 1, 0] == 1
    for i in range(3):
        for j in range(3):
            for k, (u, v) in enumerate(zip(x, y)):
                left, right = int(u >= 450000), int(v >= 450000)
                fav = prob[i, left] * prob[j, right]
                swap = prob[i, right] * prob[j, left]
                assert z[i, j, k] == 0.5 + 0.5 * np.sign(fav - swap)


def test_exact_joint_assignments_and_null():
    ids = np.array([[0, 2], [1, 2], [2, 3], [2, 4]])
    p = a.reference_perms(ids, 6)
    assert len(np.unique(p, axis=0)) == len(p) == 4
    assert np.all(p[:, 2] == 2) and np.all(p[:, 5] == 5)
    values = np.random.default_rng(417).normal(size=(4, 4, 6, 6))
    v = a.null(values, ids, p, True)
    obs = []
    for order in p:
        obs.append(np.mean([values[i, :, order[b], order[c]] for i, (b, c) in enumerate(ids)], axis=0))
    for k, t in enumerate(("joint", "one", "full_profile", "matched_profile")):
        assert v[t]["observed"] == pytest.approx(obs[0][k])
        assert v[t]["mean"] == pytest.approx(np.mean(obs, axis=0)[k])
        assert v[t]["at_least"] == sum(x[k] >= obs[0][k] for x in obs)


def test_disjoint_excludes_both_reuses():
    d = np.array([150_000])
    cases = [
        a.Trial(j, j, p, q, d, d, d, d)
        for j, (p, q) in enumerate([((3, 4), 1), ((1, 2), 1), ((3, 5), 2), ((6, 8), 2)])
    ]
    assert a.independent(cases) == [0, 3]


def test_profile_comparison_agrees_with_assignment():
    a1 = np.array([110000, 200000, 250000])
    b = np.array([600000, 300000, 320000])
    ref = [{"main": a1}, {"main": b}]
    z = a.paired(b, a1, ref)
    assert z[0, 1] == a.m.assignment([b, a1], ref)["credit"] == 0.0
    assert z[1, 0] == 1.0 and z[1, 1] == 0.5
