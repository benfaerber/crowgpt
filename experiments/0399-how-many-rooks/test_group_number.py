import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import group_number as g  # isort: skip
import numpy as np


def test_running_minimum_and_roster_limit():
    prob = np.array([[0.1, 0.9, 0.8], [0.6, 0.7, 0.7], [0.99, 0.99, 1], [0.5, 0.0, 0.0]])
    expected = [2, 5, 3, 2]
    np.testing.assert_equal(g.sizes(prob, np.array([10, 10, 3, 10])), expected)


def test_labels_and_name_order_cannot_inform_count():
    rng = np.random.default_rng(9)
    x = {
        "year": np.array([2022, 2020] * 30),
        "size": np.array([2, 3, 3] * 20),
        "length": rng.uniform(0.1, 2, 60),
        "mixed": rng.random((60, 7)),
        "day": np.arange(60),
    }
    other = {**x, "mixed": x["mixed"][:, ::-1], "size": np.zeros(60, int)}
    np.testing.assert_equal(g.predict(x, other, "mixed"), g.predict(x, x, "mixed"))
    assert g.features(x, "mixed").shape == (60, 13)
    assert g.features(x, "length").shape == (60, 2)


def test_exact_and_partial():
    d = {
        "names": np.array([[1, 1, 1], [1, 1, 0]]),
        "size": np.array([3, 2]),
        "mixed": np.array([[1, 0.5, 0.1], [0.1, 0.9, 0.2]]),
    }
    result = g.score(d, "mixed", np.array([2, 2]))
    np.testing.assert_equal(result["right"], [False, False])
    np.testing.assert_equal(result["common"], [2, 1])
