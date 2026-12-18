import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import untrained_voices as uv  # isort: skip

import numpy as np


def test_matching_and_once():
    keys = np.array([0, 0, 0, 1, 1, 2, 2])
    labels = np.array([0, 0, 1, 0, 0, 1, 0])
    base = np.ones(7, bool)
    base[0] = False
    v = uv.once(keys, labels, base)
    assert np.array_equal(np.flatnonzero(v), [1, 2, 3, 5, 6])
    match = uv.matched(keys, base, v, 401)
    assert not match[0] and np.array_equal(np.bincount(keys[match]), [2, 1, 2])


def test_empty_cells_neutral():
    keys = np.array([1, 1, 2])
    p = np.array([1, 0, 1])
    rates, n = uv.table(keys, p, np.ones(3, bool))
    assert rates[0, 0, 1] == 0.5 and rates[0, 0, 2] == 0 and np.isnan(rates[0, 0, 3])
    assert n[0, 0, 1] == 2
    y = uv.sc.residual(rates[0])
    assert np.array_equal(y[0, :4], [0, 0.25, -0.25, 0])


def test_shuffled_indices_invert_calendar():
    log = {
        "last": np.ones(36, bool),
        "index": np.zeros(36, int),
        "bird": np.repeat(np.arange(12), 3),
        "goal": np.tile([8, 2, 5], 12),
    }
    labels, present = uv.ids_and_order(log)
    for i, (ids, order, shuffle) in labels.items():
        assert np.array_equal(ids[order], [8, 2, 5])
        assert present[i].sum() == 3 and sorted(shuffle) == [0, 1, 2]
