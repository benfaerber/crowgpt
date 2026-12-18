import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from swaps import assign, contrast, exchanges, rank_score  # isort: skip

import itertools

import numpy as np
import pytest
from clocks import DESIGN, GRID, LAST, evaluate, objective, reference
from rooks import Group, Mark
from scipy.optimize import check_grad


def test_uniform_among_all_feasible_permutations():
    d = np.arange(4)
    limit = np.array([1, 2, 3, 3])
    valid = {x for x in itertools.permutations(d) if (np.array(x) <= limit).all()}
    permutations = assign(d, limit, 24000, np.random.default_rng(64))
    rows, counts = np.unique(permutations, axis=0, return_counts=True)
    assert set(map(tuple, rows)) == valid
    assert np.max(abs(counts - 24000 / len(rows))) < 200
    with pytest.raises(ValueError):
        assign(d, [1, 1, 1, 3], 1, np.random.default_rng(67))


def test_impossible_swaps_cause_apparent_concordance():
    d = np.array([100000, 300000])
    lag = np.array([200000, 400000])
    assert rank_score(contrast(d, lag, lag - 50000, False)) == 1
    assert rank_score(contrast(d, lag, lag - 50000)) == 0.5
    assert rank_score(contrast(d, lag + 150000, lag + 100000)) == 1


def test_anchors_and_truncation():
    group = Group(("a", "b"), ("M", "F"), ((0, 1),))
    rows = [
        Mark(0, 150000, "a", False),
        Mark(200000, 400000, "b", False),
        Mark(401000, 540000, "Inc", False),
        Mark(490000, 600000, "b", False),
        Mark(650000, 750000, "a", False),
    ]
    data = {2020: {"file": rows}}
    for reverse in (True, False):
        q = exchanges(data, {2020: group}, (2020,), reverse=reverse)
        assert len(q) == 1 and q[0].gap == 50000 and q[0].mate
        assert q[0].d == (200000 if reverse else 150000)


def test_probability_mass_and_exponential_equivalence():
    f = np.exp(-GRID / 37.0)
    for d in (8, 23, 125):
        g = np.arange(5, LAST - d + 1)
        v = np.full(len(g), d)
        cumulative = evaluate(v, g, f, 0, 50000)
        assert np.isclose(np.exp2(cumulative).sum(), 1)
        np.testing.assert_allclose(cumulative, evaluate(v, g, f, 1, 50000))


def test_likelihood_gradient():
    v = np.random.default_rng(12).normal(size=DESIGN.shape[1])
    count = np.bincount([50, 71, 88], minlength=LAST + 1)
    shift, mask = reference(0.5, 50000)
    args = (np.array([2, 1]), mask[[80, 60]], count)
    assert shift[80] == 40
    error = check_grad(lambda x: objective(x, *args)[0], lambda x: objective(x, *args)[1], v)
    assert error < 1e-5
