import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import replay_pairs as m  # isort: skip
import numpy as np


def test_intervals_do_not_cross_a_gap():
    t = np.arange(5) * 100
    d = {"t": t, "segment": np.array([0, 0, 0, 1, 1])}
    np.testing.assert_equal(
        m.available(d, t >= 0, np.array([0, -1, 100, 300, 200]), np.array([200, 200, 300, 400, 401])),
        [True, False, False, True, False],
    )


def test_project_original_and_filter_other_voice():
    clock = np.array([0, 3, 3.4, 3.7, 6.5, 10, 11, 11.6, 14])
    x = {
        "t": np.rint(clock * 1e6).astype(int),
        "day": np.zeros(9, int),
        "side": np.array([0, 0, 0, 1, 0, 0, 0, 0, 0]),
        "segment": np.zeros(9, int),
    }
    x["end"] = x["t"] + 110_000
    y = {
        "t": np.array([0, 4700000, 4890000, 16_000_000]),
        "segment": np.zeros(4, int),
        "day": np.zeros(4, int),
        "side": np.array([0, 1, 1, 0]),
    }
    day = m.assign(x, y, 0, 0, 1, np.array([0, 1, 4]), [1.0, 0.0])
    assert day.pair[1] and not day.confirmed[1] and day.single[3]
    assert day.t[1] == 4_000_000 and day.delay[1] == 400_000
    assert day.clean.tolist() == [4890000]


def test_each_pair_sets_its_own_single_call_delay():
    t = np.arange(6) * 10_000_000 + 2_000_000
    y = np.array([t[0] + 850000, t[1] + 300000, t[2] + 1010000, t[3] - 400000, t[5] - 300000])
    solo = np.arange(6) > 0
    l = np.full(6, 110000)
    d = m.Day(t, np.full(6, 500000), l, l.copy(), t, solo, ~solo, np.ones(6, bool), y, y)
    pre, b, a, both, gain, *_ = m.compare(d)[0]
    assert np.allclose([pre, b, a, both, gain], [0.8 / 3, 0.2, 0.2, 1.0, 1.0 - 0.4 + 0.8 / 3])
    assert np.isclose(m.compare(d, guard="subtract")[0][4], 1.0 - 0.4 + 0.8)
    d.length_b[0] += 25_000
    assert m.compare(d, guard="length") == []
