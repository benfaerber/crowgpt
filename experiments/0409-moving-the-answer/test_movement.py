import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import movement as m  # isort: skip
import numpy as np


def test_steps_and_both_endpoints():
    x = np.array([0, 99999, 100000, 200000, 300000, 500000])
    np.testing.assert_equal(m.two(x, 0), [2, 1])
    assert m.silence(x, 1, 99999)
    assert not m.silence(x, 0, 99999)


def test_longer_distance_requires_empty_middle():
    n = 8
    p = np.array([0, 0, 0, 0, 1, 0, 1, 0], bool)
    d = {
        "time": 5_000_000 + np.arange(n) * 500000,
        "pred": p,
        "support": np.ones(n, int),
        "votes": p.astype(int),
        "piece": np.zeros(n, int),
        "score": np.ones(n, bool),
        "detections": p.astype(int),
        "error": np.where(p, 0.0, np.inf),
        "segment": np.zeros(n, int),
    }
    assert m.dt.exposure(d, 0.5, 2)["group"].tolist() == [3]
    p[5] = True
    assert not len(m.dt.exposure(d, 0.5, 2)["group"])


def test_constant_baseline_change_has_zero_signed_shift():
    x = np.array([[2, 2], [5, 3], [2, 2], [6, 4]])
    result = m.random_contrast({"main": x, "code": np.arange(4)})
    assert result["gain"] == 0
    x[3] = [5, 5]
    result = m.random_contrast({"main": x, "code": np.arange(4)})
    assert result["gain"] == 2


def test_natural_replay_restrict_previous_call():
    t = np.arange(6) * 10_000_000 + 2_000_000
    y = np.array([t[0] + 350000, t[0] + 860000, t[3] + 800000])
    solo = np.arange(6) > 0
    lengths = np.full(6, 100000)
    d = m.rp.Day(
        t,
        np.full(6, 500000),
        lengths,
        lengths,
        t,
        solo,
        ~solo,
        np.ones(6, bool),
        y,
        y,
        np.full(6, 3_000_000),
    )
    rows = m.natural_day(d, "main")
    assert len(rows) == 1
    assert np.isclose(m.point(rows[0], 1)["gain"], 0.8)
    assert not m.natural_day(d, "between")
    assert not m.natural_day(d, "silent")
    d.replies = y[1:]
    assert len(m.natural_day(d, "silent")) == 1
    d.observed_before[1] = 2_100_000
    assert not m.natural_day(d, "silent")
