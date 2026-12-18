import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import presentation as m  # isort: skip
import numpy as np


def test_rescale_slow_and_fast():
    rng = np.random.default_rng(42)
    index = np.flatnonzero(rng.random(14000) < 0.1)
    v = m.regular(11 + index * 1.000029 + rng.normal(0, 0.01, len(index)), 1)
    w = m.regular(3 + index * 0.500014 + rng.normal(0, 0.01, len(index)), 0.5)
    np.testing.assert_equal(v, w)
    assert v.sum() == len(index)


def test_prediction_does_not_see_the_held_out_calls():
    rng = np.random.default_rng(999)
    times = 5 + np.flatnonzero(rng.random(12000) < 0.1) * 0.500015
    donor = m.split(2008, times, np.zeros(len(times), int))
    for h in (0, 1):
        z = m.fold(times, 500, 1700, 0.5, h, [donor])
        scrubbed = times[~m.parity(times, h)]
        v = m.fold(scrubbed, 500, 1700, 0.5, h, [donor])
        for key in ("time", "score", "pred", "support", "votes"):
            np.testing.assert_equal(z[key], v[key])
        q = z["score"]
        assert q.any() and np.all(z["support"][q])
        assert (v["detections"][q] == 0).all()
        np.testing.assert_equal(z["pred"][q], z["detections"][q] > 0)


def test_coverage_and_multiple_events():
    d = {
        "score": np.ones(4, bool),
        "support": np.array([1, 1, 1, 0]),
        "pred": np.array([1, 1, 0, 1], bool),
        "detections": np.array([2, 0, 1, 1]),
        "error": np.array([0.02, np.inf, 0.13, 0.03]),
    }
    s = m.summary(d, 4, 1)
    assert s["covered"] == 3 and s["true_positive"] == 1
    assert s["recovery"] == 1 / 3 and s["predictive_value"] == 0.5 and s["multiple"] == 1
    assert s["covered_slots"] == 3


def test_exclude_duplicate_votes():
    rng = np.random.default_rng(19)
    a = 1 + np.flatnonzero(rng.random(5000) < 0.1) * 0.5
    donor = m.split(2007, a, np.zeros(len(a), int))
    y = donor[0].slots
    pred, n, v = m.vote(y, np.arange(len(y)) % 2 == 0, [donor + donor])
    assert (n == 1).all() and np.all(y == pred) and np.all(v == y)
