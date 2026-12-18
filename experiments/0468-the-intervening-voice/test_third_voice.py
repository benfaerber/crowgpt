import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import third_voice as tv  # isort: skip

import numpy as np


def test_order_restricted_to_same_sex():
    p = np.array([[0.5, 0.1, 0.4], [0.1, 0.5, 0.4]])
    labels = np.array([1, 0])
    sex = np.array(["M", "F", "F"])
    assert tv.rank(p, labels, sex) == ([3, 3], [2, 1])
