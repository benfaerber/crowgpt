import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vibration as v  # isort: skip

import numpy as np
import soundfile as sf


def test_phase_and_rejection():
    t = np.arange(46875 * 8) / 46875
    src = np.cos(2 * np.pi * 17 * t + 0.3)
    y = v.convert(src, 46875, 50)
    error = y - np.cos(2 * np.pi * 17 * np.arange(len(y)) / 50 + 0.3)
    assert abs(error[40:-40]).max() < 0.0001
    for hz in (33, 183, 217, 783, 817, 1617, 4500):
        z = v.convert(np.cos(2 * np.pi * hz * t + 0.5), 46875, 50)
        assert abs(z[40:-40]).max() < 0.0001


def test_sixth_order_attenuation_and_chunk_edge(tmp_path):
    path = tmp_path / "mic.wav"
    for rate in (46875, 187500):
        t = np.arange(32 * rate) / rate
        z = 0.041 + 0.31 * np.cos(1404 * np.pi * t) + 0.04 * np.sin(2 * np.pi * 17 * t)
        z[1:3] = [-1, 1]
        z[-1] = 1
        sf.write(path, z, rate, subtype="PCM_16")
        f = v.measure(path)
        assert f["clips"].sum() == 3 and f["clips"][0] == 2 and f["clips"][-1] == 1
        target = 0.04 * np.sin(2 * np.pi * 17 * np.arange(1600) / 50)
        assert abs(f["signed"][50:-50] - target[50:-50]).max() < 0.0001
        assert f["25-50"][100:-100].max() < 0.0001


def test_mask_keeps_distance():
    r, s, n = v.ranges(5000, np.array([[60, 60.5]]), np.array([[45, 46]]))
    assert not r[40 * 50] and not r[51 * 50] and r[52 * 50] and not r[56 * 50]
    assert s.sum() == 75 and n.sum() == 20


def test_cross_half_linear_prediction():
    rng = np.random.default_rng(31)
    x = rng.normal(size=20000)
    y = np.stack([np.roll(x, k) for k in (-2, 0, 3)], 1)
    a = np.ones(len(x), bool)
    result = v.signed(x, y, a, ~a, ~a)
    for half in result:
        assert min(half["test"]["away"]["r"]) > 0.999999
        assert np.max(abs(np.array(half["test"]["minute"]["r"]))) < 0.06
        assert np.argmax(np.array(half["raw_r"]), axis=0).tolist() == [7, 5, 2]
