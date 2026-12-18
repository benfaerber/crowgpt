import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import listening as l  # isort: skip
import numpy as np


def check(times, sides, **kwargs):
    t = np.rint(np.array(times) * 1e6).astype(np.int64)
    return l.compare(t, np.asarray(sides), np.zeros(len(t), int), **kwargs)


def test_reply_edges_ties_and_no_earlier_onsets():
    for delta in (0, 0.099999, 0.1, 0.8, 0.800001):
        m = check([0, 50, 50 + delta, 80], [0, 0, 1, 1])
        if delta == 0:
            assert m[1]["initiations"] == 0 and m[0]["initiations"] == 0
        else:
            assert m[1]["matched"] == 1 and m[1]["actual"] == float(0.1 <= delta <= 0.8)
            assert m[1]["baseline"] == 0


def test_initiating_bird_repeats_and_segment_gaps():
    t = np.array([0, 50, 50.1, 50.2, 80]) * 1e6
    s = np.array([0, 0, 0, 1, 1])
    result = check(t / 1e6, s)
    assert result[1]["excess"] == 1
    assert check(t / 1e6, 1 - s) == result[::-1]
    split = l.compare(t.astype(np.int64), s, (t > 50.1e6).astype(np.int64))
    assert sum(x["matched"] for x in split) == 0


def test_local_control_matches_listener_age_and_future_calls_allowed():
    # Initiation at 5 s, previous listener call at 2 s. Use 15 and 25 s
    # as controls. Only 15 is in the same lag bin because 25 - 21 = 4.
    t = np.array([0, 2, 5, 12, 15.35, 21, 26, 30])
    s = np.array([0, 1, 0, 1, 1, 1, 0, 1])
    out = l.match(
        np.rint(t * 1e6).astype(np.int64),
        s,
        np.zeros_like(s),
        2000000,
        100000,
        800000,
        np.array([10000000, 20000000]),
    )
    np.testing.assert_equal(out[2], [1, 0, 1, 1])


def test_periodic_stimulation_and_locked_replies():
    v = np.arange(0, 120, 6)
    times = np.stack([v, v + 0.2], axis=1).ravel()
    result = check(times, np.arange(len(times)) % 2)
    assert result[1]["actual"] == 1.0
    assert result[0]["initiations"] == 0
