import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from replies import gained, np, projection, randomize, refit, weighted  # isort: skip

from peak import cutoff_choices, leave_out


def test_silence():
    assert np.array_equal(gained(np.array([0, 10, 60, 125, np.inf])), [60, 50, 0, 0, 0])
    assert np.array_equal(gained(np.array([0, 10, 60, 125, np.inf]), 180), [180, 170, 120, 55, 0])


def test_weighted_rows_against_least_squares():
    rng = np.random.default_rng(31)
    g = np.repeat(np.arange(5), 5)
    x = rng.normal(size=25)
    t = np.tile([1.0, 0.0, 0.0, 1.0, 0.0], 5)
    y = rng.normal(size=25)
    design = np.column_stack([t, x, np.eye(5)[g]])
    assert np.isclose(refit(projection(x, g), t, y), np.linalg.lstsq(design, y, rcond=None)[0][0])
    w = rng.integers(1, 5, size=(10, 25))
    for k, b in zip(w, weighted(t, y, x, g, w), strict=True):
        index = np.repeat(np.arange(len(t)), k)
        assert np.isclose(b, np.linalg.lstsq(design[index], y[index], rcond=None)[0][0])
    shuffles = randomize(t, g, rng, 40)
    assert np.all(shuffles.reshape(40, 5, 5).sum(2) == 2)


def test_peak_reproduces_all_seconds():
    rng = np.random.default_rng(13)
    n = 60
    g = np.repeat(np.arange(10), 6)
    y = rng.uniform(0, 180, n)
    y[0:5] = np.inf
    x = rng.normal(size=n)
    t = randomize(np.tile([1, 0, 0], 20), g, rng, 100)
    p = projection(x, g)
    values = refit(p, t, y[:, None] <= np.arange(1, 181))
    direct = np.where(
        values.max(1) > 1e-10, (values >= values.max(1, keepdims=True) - 1e-10).argmax(1) + 1, 180
    )
    np.testing.assert_array_equal(cutoff_choices(y, p, t), direct)
    d = {"date": g, "merged": np.arange(n) % 7, "time": y, "dist": x}
    z, _ = leave_out(d, t)
    touched = (g == 0) | (d["merged"] == 0)
    d["time"][touched] = 1
    t[:, touched] = 0
    v, _ = leave_out(d, t)
    np.testing.assert_array_equal(v[:, 0], z[:, 0])
