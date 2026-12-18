import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import falling as fg  # isort: skip

import numpy as np
from scipy import signal


def test_arrival_sign_on_a_swept_tone():
    t = np.arange(7680) / fg.SR
    ramp = signal.chirp(t, 4500, t[-1], 2400) * np.hanning(len(t))
    for lag in (129, -289):
        x = np.column_stack([np.roll(ramp, lag), ramp])
        result = fg.describe(x)
        assert abs(result["base"][0] - lag) <= 2
        assert abs(result["envelope"][0] - lag) <= 24
        assert result["base"][1] > 0.8


def test_sweep_centers_and_thresholds():
    t = np.arange(9600) / fg.SR
    down = signal.chirp(t, 4700, t[-1], 2300)
    v = fg.curve(down.astype("f"))
    centers, diff = fg.sweeps(v)
    assert 1 <= len(centers) <= 2 and np.all(diff > 450)
    assert np.all(np.diff(centers) > 7200)
    assert fg.sweeps(v[::-1])[0].size == 0
    assert fg.sweeps(fg.curve(np.zeros(len(t), "f")))[0].size == 0
    v[:, 2] = 8.5
    assert fg.sweeps(v)[0].size == 0


def test_two_sided_controls():
    m = np.array(
        [[[130, 0.5, 0.0, 0.0], [32, 0.1, 0.0, 0.0]], [[-300, 0.6, 0.0, 0.0], [100, 0.1, 0.0, 0.0]]]
    )
    obs, ctrl = fg.summary(m, np.ones(2, bool))
    assert obs["all"]["tone"] == obs["all"]["voice"] == 1
    assert ctrl["strong"]["n"] == 0
    assert sum(obs["all"]["histogram_1ms"]) == 2
