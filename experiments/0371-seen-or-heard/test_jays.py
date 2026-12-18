import itertools

import numpy as np
import pytest
from jays import (
    Sample,
    decisions,
    disjoint,
    exact,
    first,
    fit,
    house_weights,
    permutations,
)


def artificial(houses):
    x = np.zeros((len(houses), 4, 2, 2, 4))
    for i in range(3):
        x[:, i, i // 2, i % 2, 0] = 8
    return Sample(np.array(houses), list(range(len(houses))), x)


def test_repeated_sites_and_training_disjoint():
    a = artificial([1, 1, 2, 3])
    b = artificial([3, 4])
    p, q = disjoint({"A": a, "V": b})
    assert p.house.tolist() == [1, 1, 2] and q.house.tolist() == [3, 4]
    np.testing.assert_array_equal(house_weights(p.house), [0.25, 0.25, 0.5])


def test_learned_directions_generalize_on_separable_inputs():
    a = artificial([1, 2, 3])
    b = artificial([4, 5])
    for task in ("raptor", "species"):
        p, *_ = fit(a, b, task)
        assert (decisions(p, task) == 1).all()
        if task == "species":
            assert (first(p) == 1).all()
        b.x[:, :, 0, 0, 1:] = 1000
        assert (decisions(fit(a, b, task, "structure")[0], task) == 1).all()


def test_labels_are_swapped_jointly_within_site():
    p = np.random.default_rng(12).normal(size=(4, 3, 3))
    group = np.array([1, 1, 2, 3])
    x = permutations(p, "species", group)
    assert x.shape == (3, 6)
    np.testing.assert_allclose(x.mean(1), 0.5)
    measured = exact(x)
    full = list(itertools.product(*x))
    assert measured["out_of"] == len(full)
    assert measured["high"] == sum(sum(u) >= sum(full[0]) - 1e-9 for u in full)


def test_constant_inputs_are_half_and_ties_fractional():
    for task, k, m in [("raptor", 4, 1), ("species", 3, 3)]:
        p = np.zeros((4, k, m))
        x = permutations(p, task, np.array([1, 2, 3, 4]))
        assert exact(x)["p"] == 1
        assert decisions(p, task).mean() == 0.5
    assert first(p).mean() == pytest.approx(1 / 3)
