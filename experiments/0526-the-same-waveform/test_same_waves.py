import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import same_sound as ss  # isort: skip

import numpy as np


def test_signed_offset():
    x = np.random.default_rng(526).normal(size=(600, 5))
    assert ss.compare(x[40:260], x[130:], 90)
    assert ss.compare(x[130:], x[40:260], -90)
    assert not ss.compare(x[40:260], x[130:], 91)
    assert not ss.compare(x, x, len(x))


def test_smaller():
    x = np.random.default_rng(26).normal(size=(4000, 4))
    x[:, 1] *= 5
    x[:, 2] *= 4
    y = x[:, 1, None] + x[:, 2, None] + 0.1 * np.arange(4)
    z = ss.tag_score(x, y, 200, 1700, [1, 2])
    assert z.shape == (2, 4) and np.all(z[:, 0] > 0)
    assert not ss.tag_score(x, y, 200, 1700, [0, 2])[0, 0] > 0


def test_all_equal_half():
    v = {"event": "m", "file": "f", "both": np.zeros((2, 4)), "alone": None}
    w = ss.metrics([v, v])
    assert w["rms"]["both"] == 1 and w["main_events"] == 1 and w["single_n"] == 0
