import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import relative_id as ri  # isort: skip

import numpy as np


def test_additive_bias_cancels_and_column_indices_nonconsecutive():
    y = np.array([0, 0, 2, 5, 5, 5])
    logits = np.eye(6)[y]
    l = np.array([150, 149, 120, 153, 149, 150])
    for x in [logits, logits + 10 * np.arange(6) + np.sqrt(l)[:, None]]:
        r = ri.summarize(y, x, l)
        assert r["paired"]["score"] == 1 and r["paired"]["at_least"] == 1
        assert r["comparisons"] == 11
        assert r["bundle"] == [0, 2, 5]
        assert r["gaps"]["5"] == {"pairs": 1, "n": 6, "score": 1.0}
    assert r["solo"] == 0.5 and r["both"] == 0


def test_tie_fraction_and_inversion():
    y = np.arange(4)
    l = np.array([120, 130, 160, 181])
    r = ri.summarize(y, np.ones((4, 4)), l)
    assert r["solo"] == 0.5 and r["paired"]["score"] == 0.5 and r["paired"]["ties"] == 24
    assert r["gaps"]["5"]["score"] is None
    assert ri.summarize(y, -np.eye(4), l)["paired"]["score"] == 0


def test_swap_weight_per_pair_then_per_bird_pair():
    y = np.array([0, 0, 0, 1, 1, 2])
    x = np.array([[2, 0, 0], [1, 0, 0], [0, 3, 0], [0, 1, 0], [0, 2, 0], [0, 0, 1]])
    r = ri.summarize(y, x, np.zeros(len(y)))
    assert r["rows"][0]["paired"] == 4 / 6
    assert abs(r["paired"]["score"] - 8 / 9) < 1e-10
