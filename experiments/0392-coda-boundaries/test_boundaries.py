from boundaries import S, Triple, advantage, np, required


def test_entirely_sound():
    x = Triple(100, (4 * S, 3 * S), (2 * S, S, S), (5, 4, 5))
    y = Triple(260, (5 * S, 3 * S), (3 * S, S, S), (5, 4, 5))
    assert advantage(x.parts()["start"], y.parts()["start"])[0] == 1
    assert advantage(x.parts()["silence"], y.parts()["silence"])[0] == 0


def test_worst_case():
    rng = np.random.default_rng(44)
    for _ in range(100):
        a, b, g, h = rng.integers(2 * S, 8 * S, 4)
        t, u = rng.integers(0, S, 2)
        x = Triple(t, (a, b), (), ())
        y = Triple(u, (g, h), (), ())
        actual = max(
            max(abs((t - i) - (u - k)), abs((t + j) - (u + l)))
            for i, j in [(a, b), (b, a)]
            for k, l in [(g, h), (h, g)]
        )
        assert required(x, y) == actual
