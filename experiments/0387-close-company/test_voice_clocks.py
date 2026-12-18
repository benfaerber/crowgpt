from voice_clocks import (
    WINDOWS,
    chance,
    clocks,
    concurrent,
    forecast,
    normalize,
    np,
    strongest,
)


def test_symmetric_lag_product():
    t = np.array([0, 100000, 300000, 870000, 1000000, 1000000, 3000000, 67000000])
    p = np.random.default_rng(1).uniform(size=(len(t), 3))
    for lo, hi in WINDOWS:
        match = t[:, None] - t[None, :]
        target = p.T @ ((np.abs(match) > lo) & (np.abs(match) <= hi)) @ p
        np.testing.assert_allclose(target, forecast(t, (lo, hi), p))
    assert chance((0, 2000000), 2000000) == 1
    assert chance((0, 1), 2) == 0.75
    assert chance((2, 3), 2) == 0


def test_same_call_and_distinct_baseline():
    x = np.array([[0.2, 0.5]])
    a = clocks(np.array([0]), x, 3000000)
    assert a[1, 0, 1] == 0.1
    assert not np.any(a[2:])
    np.testing.assert_allclose(normalize(a)[0, 0, 1], np.sqrt(0.1))


def test_strongest_and_frames():
    h = np.zeros((42, 3))
    h[5] = (0.8, 0.6, 0.4)
    h[8, 1] = 0.3
    h[11, 2] = 0.7
    t, x = concurrent(h)
    assert len(t) == 2
    np.testing.assert_allclose(x, h[[5, 11]])
    np.testing.assert_allclose(strongest(x), [[0.8, 0, 0], [0, 0, 0.7]])
