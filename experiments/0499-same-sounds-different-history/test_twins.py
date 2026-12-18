import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twins as tw  # isort: skip

import numpy as np


def test_balanced_preference():
    s = tw.ov.Switch(
        np.array([1, 2, 3]), np.arange(3), np.array([1, 2, 2]), np.zeros(3, int), np.ones(3, int)
    )
    observed = {
        (1, 1): {"a": (1, 0.5), "b": (0, 1.0)},
        (1, 2): {"d": (0, 0.21)},
        (2, 1): {"a": (0, 0.5), "c": (1, 0.4)},
        (2, 2): {"d": (1, 0.6)},
    }
    p = tw.compare(s, observed)
    z = tw.delta(p, np.array([[1, 2, 2], [2, 1, 2], [2, 2, 1]]))
    assert np.allclose(z[:2, 0], [1, -1]) and np.isnan(z[2, 0]) and np.isnan(z[:, 1:]).all()
    assert np.isnan(tw.delta(tw.compare(s, observed, 0.1), s.old[None, :])).all()
    assert np.allclose(tw.win(np.array([np.nan, 1, 0, -1])), [0, 1, 0.5, 0])


def test_target_unit():
    assert tw.nulls(
        [{"target": "one", "delta": 1}, {"target": "one", "delta": 0.7}, {"target": "two", "delta": 0}]
    ) == {"combinations": 4, "difference_tail": 2, "assignment_tail": 2}
