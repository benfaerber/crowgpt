import numpy as np
import pytest
import support as s


def test_centres_inclusive():
    v = np.zeros((30, 2))
    v[[1, 12], 0] = 10
    v[[2, 11], 1] = 8
    np.testing.assert_array_equal(s.window_max(v, 140000, 140000), [0, 8])
    np.testing.assert_array_equal(s.window_max(v, 130000, 130000), [10, 8])
    v[-1, 0] = 20
    assert s.window_max(v, 170000, 600000)[0] == 20
    with pytest.raises(ValueError):
        s.window_max(v, 60000, 50000)


def test_swapped_names_and_no_implicit_identity():
    a = np.array([[0.8, 0.2], [0.3, 0.7]])
    b = np.array([[0.9, 0.1]])
    pair = np.array([[0], [1], [340000]])
    table = {"event": np.array([0, 0]), "first": np.array([0, 1]), "second": np.array([1, 0])}
    z = s.features(table, "change", pair, a, b)
    np.testing.assert_allclose(z[:, -4:-2], [[0.56, 0.06], [0.06, 0.56]])
    q = s.features(table, "overlap", pair, a, b)
    np.testing.assert_allclose(q[0], q[1])
    renamed = {k: 1 - val if k != "event" else val for k, val in table.items()}
    np.testing.assert_allclose(z, s.features(renamed, "change", pair, a[:, ::-1], b[:, ::-1]))
