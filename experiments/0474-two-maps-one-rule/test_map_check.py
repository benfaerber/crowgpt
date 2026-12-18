import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import map_check as mc  # isort: skip

import numpy as np


def test_symmetric_choice_distance_and_shift():
    m = np.array([[[8, 2], [4, 6]], [[3, 7], [9, 1]]])
    d, t = mc.choices(m)
    assert np.allclose(d, [[0, np.log2(6 * 21) / 2], [np.log2(6 * 21) / 2, 0]])
    assert np.isclose(t, np.log2(21))
    assert np.array_equal(np.diag(mc.shift(d, t)), np.zeros(2))


def test_symmetry_and_ratio_for_permutations():
    x = mc.starts(1)[0]
    orders = np.stack([np.random.default_rng(i).permutation(11) for i in range(4)])
    expected = np.array([mc.qscore(x[p], mc.ASSIGN) for p in orders])
    assert np.allclose(mc.shuffled(x, orders), expected)
    assert np.allclose(mc.shuffled(x * 3 + 7, orders), expected)


def test_exact_triangle():
    z = mc.starts(1)[0, :3]
    d = mc.cdist(z, z)
    x, u, _ = mc.project(d, z[None, ...], False)
    assert u < 1.0e-20 and np.allclose(mc.cdist(x, x), d)
    assert np.allclose(x.mean(0), 0)


def test_rank_unchanged_by_addition():
    d = mc.cdist(mc.starts(1)[0], mc.starts(1)[0])
    s = mc.direct(d)
    t = mc.direct(mc.shift(d, 8.0))
    assert np.allclose([s["gap"], s["rank"]], [t["gap"], t["rank"]])
