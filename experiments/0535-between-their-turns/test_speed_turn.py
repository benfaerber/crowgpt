import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import quick_turn as qt  # isort: skip

import numpy as np


def test_nearest():
    events = [
        {"event_onset_sec": s, "vocalizer_idx": h}
        for s, h in zip([0, 1, 1.1, 1.7, 2.55, 10.0], [0, 0, 1, 0, 1, 1], strict=True)
    ]
    assert qt.nearest(events, 0, 1) == [(1, 2), (3, 4)]
    assert qt.nearest(events, *qt.BINS["distant"]) == [(0, 5)]


def test_folded():
    x = np.zeros((6, 3, 5, 3))
    x[:, :, :, 2] = np.arange(5)
    f, p, s = qt.profile(x)
    assert np.all(f[:, -1] == 1)
    assert np.all(f[:, 0] == 3) and not s.any() and np.all(p[:, 2] == 2)
    x[:, :, 1, 1] = 3
    assert np.all(qt.profile(x)[0][:, -1] < 1)
