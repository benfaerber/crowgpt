from joint import S, Train, c, choices, np, pairs, score, split


def test_accelerate():
    x = np.array([[0, 4, 3], [0, 4, 3], [0, 4, 3], [0, 4, 4]]) * S
    y = np.array([[0, 5, 3], [0, 3, 4], [0, 6, 5], [0, 3, 4]]) * S
    z = score(x, y)
    np.testing.assert_allclose(z[:, 0], [1, -1, 0, 0])
    np.testing.assert_allclose(z[:, 3], [1, 0, 1, 0.5])


def test_reconstruction():
    a = choices(Train(1, 0, S * np.array([3, 4, 5, 3])))
    b = choices(Train(2, S, S * np.array([5, 4, 3])))
    assert a[0, :, 0].tolist() == [3 * S, 7 * S, 12 * S]
    assert a[-1, :, 0].tolist() == [3 * S, 8 * S, 12 * S]
    w, n = pairs(a, b)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            keep = [score(u, v)[0] for u in x for v in y if abs(u[0] - v[0]) <= S]
            assert w[i, j] == sum(keep) and n[i, j] == len(keep)


def test_split_runs():
    b = c.Bout(
        1,
        "T",
        0,
        {1: tuple(c.Call(t, 0.5, 1, (0.3, 0.2), t != 12) for t in [0, 4, 8, 12, 16, 20, 24, 35, 38])},
    )
    runs = list(split(b))
    assert [x.first for x in runs] == [0, 16 * S]
    assert [x.last for x in runs] == [8 * S, 24 * S]
