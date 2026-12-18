import numpy as np
import pytest
import younger as y


def record(i, age, receiver, duration, day=0):
    return y.Record(
        y.q.Call(i, "A", receiver, day, "contact", "test", True, True),
        duration,
        "group",
        "F",
        -age,
        True,
    )


def test_permutation_and_median():
    rows = [
        record(1, 200, "X", 1),
        record(2, 200, "X", 4),
        record(3, 200, "X", 2),
        record(4, 3000, "Y", 1),
    ]
    result, (_, _, rnd) = y.compare(rows, permute=(np.random.default_rng(99), 5000))
    assert result["pairs"] == 1 and result["mean"] == 1
    assert result["log_ratio"] == pytest.approx(np.log(2))
    assert 0.47 < rnd.mean() < 0.53
    assert y.compare(rows, gap=3000)[0]["pairs"] == 0


def test_day_overlap():
    a = {1: 3.0, 2: 1.0}
    b = {1: 2.0, 3: 3.0}
    assert y.contrast(a, b, True)[0] == 1.0
    assert y.contrast(a, b)[0] == 0.375
    assert y.contrast({1: 1.0}, {2: 1.0}, True) is None
