from steady import centre, j, np, rotate_jitter


def test_hold_displacements():
    t = j.Train(2, 10000, np.array([3700001, 4400000, 3900000, 4050001]))
    x = rotate_jitter(t)
    assert len(x) == 3
    np.testing.assert_equal(x[0], j.choices(t)[0])
    grid = np.rint(np.linspace(t.first, t.last, 5)).astype(int)
    for v in x:
        assert v[0, 0] - v[0, 1] == t.first and v[-1, 0] + v[-1, 2] == t.last
        assert sorted(v[:, 0] - grid[1:-1]) == sorted(x[0, :, 0] - grid[1:-1])


def test_keep_intervals_and_mean():
    t = j.Train(2, 1000, np.array([3, 4, 7, 3, 4]) * j.S)
    x = centre(t)
    assert np.all(abs(x[:, :, 0].mean(1) - x[0, :, 0].mean()) <= 0.5)
    for row in x:
        assert sorted(np.r_[row[:, 1], row[-1, 2]]) == sorted(t.gaps)


def test_short_series():
    t = j.Train(2, 0, np.array([3, 5]) * j.S)
    assert len(rotate_jitter(t)) == 1
    assert len(centre(t)) == 2
