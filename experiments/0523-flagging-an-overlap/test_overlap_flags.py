import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import overlap_flags as fl  # isort: skip

import numpy as np


def test_direction():
    x = np.array([[0, 1, 0.2, 0.1, 0.2], [0, 2, 0.05, 0.8, 0.2], [1, 2, 0.15, 0.7, 0.6]])
    s = fl.evaluate(x, 0.1)
    assert s["false"] == s["true"] == 1
    assert s["auc"]["residual"] == 0.5 and s["hits"] == [0.5, 1, 0, 1]
    assert s["precision"] == 0.5


def test_equal_weight():
    x = np.array([[0, 0.2, 0.0, 0.2, 0.2], [1, 0.1, 0.7, 0.5, 0.3]])
    y = np.repeat([[0, 0.1, 0.9, 0.8, 0.3]], 10, axis=0)
    z = fl.together([x, y], 0.1)
    assert z["true_mean"] == 1 and z["false_mean"] == 0.5
    assert z["all"]["false"] == 10


def test_time():
    x = np.random.default_rng(22).normal(size=(2000, 4))
    z = fl.subset(x, [(5, 500, 0), (450, 773, 1), (800, 1567, 1)], 24414)
    assert z.shape == (1, 5) and z[0, 0] == 1 and z[0, 1] == 768 / 24414
