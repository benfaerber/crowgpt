import numpy as np
import quartets as q


def test_geometry_and_swap():
    rng = np.random.default_rng(382)
    for i, j, k, l in rng.normal(size=(50, 4, 12)):
        d = lambda x, y: np.sum((x - y) ** 2)
        assert (q.compare(i, j, k, l)[0] == 1) == (d(i, k) + d(j, l) < d(i, l) + d(j, k))
        np.testing.assert_allclose(q.compare(i, j, k, l)[1], -q.compare(j, i, k, l)[1])
    assert q.compare(i, i, k, l) == (0.5, 0.0)


def fake(i, a, b, d, c="food"):
    return q.Call(i, a, b, d, c, str(i), True, True)


def test_shared_day_and_context():
    x = [
        fake(0, "a", "x", 1),
        fake(1, "a", "y", 1),
        fake(2, "b", "x", 2, "move"),
        fake(3, "b", "y", 2, "move"),
    ]
    assert len(q.crossed(x, within_day=True)) == 1
    assert not q.crossed(x, same_context=True)
    x[3] = fake(3, "b", "y", 1, "move")
    assert not q.crossed(x)
    assert len(q.crossed(x, disjoint=False)) == 1
    assert q.maximum(["abcd", "abef", "cdgh"]) == 2


def test_four_distinct_dates():
    rows = [fake(i, "a", b, i) for i, b in enumerate("xyxy")]
    assert len(next(iter(q.repeated(rows).values()))) == 2
    rows[-1] = fake(3, "a", "y", 0)
    assert not q.repeated(rows)
