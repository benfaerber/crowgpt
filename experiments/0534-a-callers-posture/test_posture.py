import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import posture as pt  # isort: skip

import numpy as np


def test_direction():
    q = np.array([[0.5, 1, -1], [-1, 2, -0.1], [1, -1, -2]])
    assert pt.choose(q) == (2, -1)


def test_ruler():
    x = np.zeros((8, 4, 5, 3))
    x[:, :, 0, :] = [3.0, 0.0, 4.0]
    y, pos = pt.item(x)
    assert np.allclose(y[0, :, pt.NAMES.index("distance_beak-tail_base")], 5)
    assert np.allclose(y[0, :, pt.NAMES.index("cos_beak-tail_base")], 0.8)
    assert not y[-1].any() and not pos.any()
