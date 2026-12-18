import itertools

import numpy as np
from rooks import SECOND, Group, Mark, features, schedule, score


def mark(time, name):
    return Mark(round(time * SECOND), round((time + 0.2) * SECOND), name, False)


def test_counts():
    g = Group(tuple("ABCD"), tuple("MMFF"), ((0, 1),))
    events = [
        mark(t, k)
        for t, k in [(0, "A"), (0.1, "Inc"), (0.3, "B"), (1, "B"), (2, "C"), (2.5, "B"), (12, "D")]
    ]
    n, close, later = schedule(g, events)
    np.testing.assert_array_equal(n.diagonal(), [1, 3, 1, 1])
    np.testing.assert_array_equal(close, [[0, 2, 0, 0], [2, 0, 2, 0], [0, 2, 0, 0], [0, 0, 0, 0]])
    np.testing.assert_array_equal(later, [[0, 1, 0, 1], [1, 0, 0, 3], [0, 0, 0, 1], [1, 3, 1, 0]])
    assert schedule(g, events, "adjacent")[1, 0, 1] == 0
    assert schedule(g, events, "adjacent")[1, 1, 2] == 1
    assert schedule(g, events, "cap")[1, 0, 1] == 1
    assert schedule(g, events, "opening")[0].trace() == 1
    np.testing.assert_allclose(
        features(np.array([n, close, later]))[:, 0, 1], [2 / np.sqrt(3), 1 / np.sqrt(3), 3 / 1.1]
    )


def test_ranks():
    g = Group(tuple("ABCDEF"), tuple("MMMFFF"), ((0, 1, 3),))
    null = features(schedule(g, []))
    np.testing.assert_allclose(score(g, null), 0.5)
    x = np.array(
        [
            [0, 7, 3, 8, 4, 8],
            [7, 0, 5, 6, 7, 3],
            [3, 5, 0, 8, 3, 3],
            [8, 6, 8, 0, 5, 7],
            [4, 7, 3, 5, 0, 4],
            [8, 3, 3, 7, 4, 0],
        ]
    )
    # A: B beats C, D beats E and ties F. B: A beats C, D loses to E,
    # beats F. D: A ties C, B loses to C.
    assert score(g, x) == (1 + 0.75 + 1 + 0.5 + 0.5 + 0) / 6
    order = np.array(
        [a + b for a in itertools.permutations(range(3)) for b in itertools.permutations(range(3, 6))]
    )
    sims = score(g, np.stack([x, -x]), order)
    np.testing.assert_allclose(sims.mean(1), 0.5)
    for r, perm in enumerate(order):
        assert np.isclose(score(g, x[perm][:, perm]), sims[0, r])
    assert score(g, x, first=True) == (1 + 0.5 + 1 + 0 + 0.5 + 0) / 6


if __name__ == "__main__":
    test_counts()
    test_ranks()
