import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import label_order as lo  # isort: skip

import numpy as np


def test_reorder_two_axes():
    local = np.array([2, 0, 1])
    train = np.array([2, 2, 0, 1, 2])
    global_counts = np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]])
    stored = global_counts[np.ix_(local, local)]
    assert np.array_equal(lo.order(train), local)
    assert np.array_equal(lo.align(stored, train), global_counts)
    assert not np.array_equal(stored.sum(1), global_counts.sum(1))
    assert np.trace(stored) == np.trace(global_counts)


def test_linear_rule_and_validation():
    rng = np.random.default_rng(473)
    y = np.repeat([0, 1, 2], 22)
    x = np.eye(3)[y] + rng.normal(size=(66, 3)) * 0.04
    z, root = lo.classify(x, y, np.arange(66) % 22 < 2)
    assert root > 0.0 and np.array_equal(z, 2 * np.eye(3))


def test_class_balanced_accuracy():
    m = np.array([[[1, 0, 0], [1, 0, 0], [0, 1, 2]]])
    t = lo.metrics(m, ["AG", "DI", "SO"])
    assert t["within_errors"] == 1 and t["accuracy"] == 0.6 and np.isclose(t["recall"], 5 / 9)
