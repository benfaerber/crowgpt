import numpy as np
from colour import SECOND, SR, split
from parallel_change import Stratum, alignment, analyze, exchanges, pairs, rotated
from rooks import Group


def test_colour_gain_and_frequency():
    v = np.arange(SR // 4) / SR
    signal = sum(a * np.sin(2 * np.pi * f * v) for f, a in ((771, 1), (1500, 0.5), (3000, 0.6)))
    a, b = split(signal)
    x, y = split(0.2 * signal)
    np.testing.assert_allclose(a, x, atol=1e-8)
    np.testing.assert_allclose(b, y, atol=1e-8)
    assert np.isclose(a @ a, 1)
    assert np.linalg.norm(split(np.sin(2 * np.pi * 1112 * v))[0] - a) > 0.5


def test_real_or_crossed_labels_equals_assignment_by_distance():
    rng = np.random.default_rng(37)
    x = rng.standard_normal((36, 14))
    i, j, k, l = np.arange(36).reshape(4, 9)
    score = alignment(x, i, j, k, l)
    own = ((x[i] - x[j]) ** 2 + (x[k] - x[l]) ** 2).sum(1)
    swapped = ((x[i] - x[l]) ** 2 + (x[k] - x[j]) ** 2).sum(1)
    np.testing.assert_array_equal(score, (own < swapped).astype(float))
    np.testing.assert_array_equal(score + alignment(x, i, l, k, j), np.ones(9))


def test_exchanges_and_exclusion():
    data = {
        "stem": np.repeat("20200101a", 10),
        "row": np.arange(10),
        "start": np.array([0, 0.4, 2, 2.4, 5, 5.4, 12, 13, 20, 20.4]) * SECOND,
        "name": np.array(list("AB" * 5)),
    }
    data["end"] = data["start"] + 300000
    data["row"][-1] += 1
    g = Group(("A", "B"), ("F", "M"), ((0, 1),))
    items = exchanges(data, {2020: g})
    assert len(items) == 1
    r = items[0]
    assert r.mate
    np.testing.assert_array_equal(r.first, [0, 2, 4])
    lo, hi = pairs(r, data)
    np.testing.assert_array_equal([lo, hi], [[0], [2]])


def test_rotating_only_the_follower_and_ties():
    s = Stratum("20200101a", ("A", "B"), np.arange(3), np.arange(3, 6), True)
    x = np.array([1, 2, 3, 1, 2, 3])
    np.testing.assert_array_equal(rotated(s, x, *np.triu_indices(3, 1)), [3, 1, 1])
    np.testing.assert_array_equal(rotated(s, np.zeros(6), *np.triu_indices(3, 1)), [1.5] * 3)


def test_imposed_alignment_and_anti_alignment():
    days = [f"202001{i:02}" for i in range(1, 13)]
    rows = [
        Stratum(day, ("A", "B"), np.arange(0, 20, 2) + 20 * i, np.arange(1, 20, 2) + 20 * i, False)
        for i, day in enumerate(days)
    ]
    x = np.repeat(np.arange(120), 2)
    data = {
        "start": np.arange(len(x)) * 5 * SECOND,
        "duration": x,
        "fine": np.column_stack([x * np.tile([1, -1], 120), np.zeros(len(x))]),
    }
    out = analyze(data, rows, {"2020": days}, tests=True, fields=("duration", "fine"), perms=999)
    assert out["duration"]["score"] == 1.0
    assert out["fine"]["score"] == 0.0
    assert out["fine"]["holm"] < 0.01
    assert not out["fine"]["meets_development"]
