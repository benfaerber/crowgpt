import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stimulus as st  # isort: skip
import numpy as np


def test_training_mask_and_equal_subject_weight():
    train = {k: st.Set(k, s, set(), {}) for k, s in enumerate(["a", "a", "b", "c", "d"])}
    scores = dict(enumerate([0.0, 1.0, 1.0, 10.0, 10.0]))
    value, n = st.combine(train, scores, {"c", "d"})
    assert n == 2 and value == 0.75


def test_current_stimulus_not_that_in_reply_recording():
    t = np.rint(np.array([0.0, 3.0, 3.2, 7.0, 7.25, 10.0, 12.5, 12.8, 13.5]) * 1e6).astype(int)
    x = {
        "t": t,
        "end": t + 120000,
        "day": np.zeros(len(t), int),
        "segment": np.zeros(len(t), int),
        "side": np.array([1, 0, 1, 0, 1, 1, 0, 0, 0]),
        "features": np.column_stack([t, t]),
    }
    y = {**x, "features": np.ones_like(x["features"])}
    z = st.prepare(x, y, np.array([1, 3, 6]), np.array([1, 3, 6]))
    np.testing.assert_equal(z["answer"], [True, False])
    np.testing.assert_equal(z["features"][:, 0], t[[3, 6]])
    np.testing.assert_equal(z["isolated"], [True, False])


def test_midrank_and_mann_whitney_with_ties_and_missing():
    x = np.array([1.0, 1.0, 2.0, np.nan, 3.0, 4.0])[:, None]
    v = st.rank(x)
    np.testing.assert_equal(v[:, 0], [-0.75, -0.75, 0.0, 0.0, 0.5, 1.0])
    d = {
        "time": np.arange(6) * 60000000,
        "day": np.zeros(6),
        "answer": np.array([0, 1, 0, 1, 1, 1], bool),
    }
    z = st.tally(d, v[:, 0])
    assert z["n"] == 6 and z["yes"] == 4 and z["score"] == 0.75
    assert st.tally(d, v[:, 0], keep=np.zeros(6, bool))["n"] == 0
