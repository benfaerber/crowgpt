import numpy as np
import recipient_model as m


def example():
    rng = np.random.default_rng(12)
    sample = rng.normal(size=(4, 21, 10)) + rng.normal(size=10) * 0.3
    weights = rng.integers(0, 4, size=(4, 21))
    weights[-1] = 0
    weights[0] = 1
    return sample, weights


def test_batch_matches_augmented_equations():
    x, w = example()
    for a, b in ((x, w), (x[0], w), (x, w[:1])):
        coefs = m.fit(a, b)
        for i, (F, z) in enumerate(
            zip(np.broadcast_to(a, x.shape), np.broadcast_to(b, w.shape), strict=True)
        ):
            if not z.sum():
                assert (coefs[i] == 0).all()
                continue
            g = np.repeat(F, z, axis=0)
            scale = np.sqrt((g * g).mean(0))
            X = np.r_[g / scale, np.sqrt(len(g)) * np.eye(F.shape[1])]
            y = np.r_[np.ones(len(g)), np.zeros(F.shape[1])]
            expected = np.linalg.lstsq(X, y, rcond=None)[0] / scale
            np.testing.assert_allclose(coefs[i], expected, atol=1e-10)


def test_date_flip_map_and_control():
    x, _ = example()
    t = {"days": np.arange(7), "pair": np.zeros(21, int), "day": np.repeat(np.arange(7), 3)}
    folds = [m.w.Fold((2, 3), 1, 0, np.arange(15), np.arange(15, 21))]
    M = m.reversal(t, folds, x[0])
    z = np.random.default_rng(40).choice([-1, 1], (10, 7))
    signs = z[:, t["day"]]
    y = m.decisions(t, folds, signs[:, :, None] * x[0])
    other = 0.5 + 0.5 * m.w.sign((z @ M.T) * signs)
    np.testing.assert_array_equal(other[:, 15:], y[:, 15:])
    assert np.isnan(y[:, :15]).all()
    assert np.isfinite(m.on_residual(t, folds, x[0], x[0, :, :2])[15:]).all()


def test_shared_signs_refit_nuisance_equivalently():
    import compare_rules as c

    x, _ = example()
    days = np.arange(21) % 7
    parts = [m.w.Fold((2, 3), 1, 0, np.arange(15), np.arange(15, 21))]
    mat = c.subtract_cues(x[0], x[1, :, :3], parts, (days, 7))
    s = np.random.default_rng(87).choice([-1, 1], (15, 7))
    z = s[:, days]
    y = c.subtract_cues(x[0] * z[:, :, None], x[1, :, :3] * z[:, :, None], parts)
    direct = 0.5 + 0.5 * m.w.sign((s @ mat.T) * z)
    np.testing.assert_array_equal(direct[:, 15:], y[:, 15:])
