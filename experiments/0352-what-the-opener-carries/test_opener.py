import numpy as np
import pytest
from opener import Matches, history, match, predict
from rooks import SECOND, Group, Mark


def test_weights_and_folds():
    m = Matches(
        np.array([0, 0, 1, 2]),
        np.array([3, 4, 5, 6]),
        np.array([1, 1, 1, 2]),
        np.array([0, 0, 0, 1]),
        np.array([0, 0, 1, 1]),
        np.array(["a", "a", "b", "b"]),
    )
    np.testing.assert_allclose(m.weight(np.full(4, True)), [1 / 8, 1 / 8, 1 / 4, 1 / 2])
    x = np.array([[2], [3], [4], [-1], [0], [1], [1]], float)
    p = predict({"x": x}, m, rules={"score": ("x",)})
    assert (p["score"] > 0).all()
    m.date[0] = 1
    with pytest.raises(AssertionError):
        predict({"x": x}, m, rules={"score": ("x",)})


def test_exclude_future_activity():
    g = Group(("A", "B", "C"), ("M", "F", "F"), ((0, 1),))
    stem = "20201220_1"
    marks = [Mark(t * SECOND, round((t + 0.5) * SECOND), name, False) for t, name in enumerate("BACAB")]
    part = {
        "start": np.array([SECOND, 3 * SECOND]),
        "end": np.array([1.5, 3.5]) * SECOND,
        "stem": np.array([stem, stem]),
        "row": np.array([1, 3]),
    }
    v = match(part, np.zeros(2, dtype=int), g, {stem: marks})
    assert list(v.pos) == [1] and list(v.neg) == [0]
    assert list(np.expm1(part["history"][0, [1, 6, 11]])) == [0, 1, 0]
    assert np.isclose(np.expm1(history(3, marks, g, 0, range(3))[5]), 3)
    # If the C were unnamed, the next name cannot be used instead.
    marks[2] = Mark(2 * SECOND, round(2.5 * SECOND), "Inc", False)
    with pytest.raises(ValueError):
        match(part, np.zeros(2, dtype=int), g, {stem: marks})
