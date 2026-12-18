import numpy as np
import pytest
from extract import eligible, spectral
from rooks import SECOND, Group, Mark, schedule
from voice import counts, fit_fold, matrix, neighbors


def clip_mark(t, t2, k):
    return Mark(round(t * SECOND), round(t2 * SECOND), k, False)


def test_guards():
    marks = [
        clip_mark(0.4, 1.2, "Inc"),
        clip_mark(0.5, 0.8, "A"),
        clip_mark(1, 1.25, "B"),
        clip_mark(1.3, 1.4, "A"),
        clip_mark(1.6, 1.9, "B"),
        clip_mark(1.93, 1.99, "C"),
        clip_mark(4, 4.5, "C"),
    ]
    choices = list(eligible(marks, 8 * SECOND))
    assert [r[0] for r in choices] == [3, 6]
    assert choices[0][1] == 50000
    for _, _, q in choices:
        assert q > 0 and all(q >= m.end + 300000 or q + 460000 <= m.start for m in marks)


def test_counts_same_as_direct():
    g = Group(tuple("ABC"), tuple("FFF"), ((0, 1),))
    onsets = np.array([0, 0.4, 0.9, 1.4, 2.0, 12.0, 0.1, 0.7]) * SECOND
    files = np.array([0] * 6 + [1, 1])
    labels = np.array([0, 0, 2, 1, 2, 1, 1, 2])
    pairs = neighbors({"start": onsets, "stem": files})
    assert (pairs[2] <= SECOND).sum() == 7  # six in file 0, one in file 1
    reference = sum(
        schedule(
            g,
            [
                Mark(int(t), int(t + 80000), g.names[k], False)
                for t, k, f in zip(onsets, labels, files)
                if f == day
            ],
        )
        for day in (0, 1)
    )
    np.testing.assert_array_equal(counts(g, pairs, labels, files < 2), reference)


def test_train_only():
    x = np.arange(18, dtype=float).reshape(9, 2)
    train = np.arange(6)
    test = np.arange(6, 9)
    normal, _ = matrix(x, train, test)
    x[6:] += 10000
    np.testing.assert_array_equal(normal, matrix(x, train, test)[0])
    data = {"date": np.arange(9) // 3, "signal": x}
    y = np.arange(9) % 3
    p = fit_fold(data, y, train, test, ["signal"], 4)
    y[test] = 3
    assert not p[:, 3].any()
    np.testing.assert_array_equal(p, fit_fold(data, y, train, test, ["signal"], 4))
    with pytest.raises(AssertionError):
        fit_fold(data, y, train, train, ["signal"], 4)


def test_gain():
    wave = np.random.default_rng(0).normal(0, 0.1, 8000)
    np.testing.assert_allclose(spectral(wave), spectral(0.5 * wave), atol=1e-6)
