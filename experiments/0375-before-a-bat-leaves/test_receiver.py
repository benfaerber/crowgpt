import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from interactions import Trial, frame, FS, WINDOW  # isort: skip

import numpy as np
from bat_nulls import Evaluation, fixed_days, shuffled
from matched import differences, estimate, group_scores, predict, rows
from measure import windows


def trial(i, a, b, t, outcome):
    return Trial(i, a, b, 9, 2, t, "x", "y", 0, FS, ((50001, 90000), (94000, 130000)), 3, outcome)


def fixture():
    rng = np.random.default_rng(66)
    m = []
    for i in range(18):
        for j in range(i % 3 + 2):
            a = i % 4
            b = 8 + (i % 3)
            r = trial(
                len(m), a, b, f"2012-01-{1 + i // 2:02d}", 3 if j == 0 else (2 if j % 2 == 1 else 4)
            )
            m.append(r)
    d = frame(m)
    x = rng.normal(size=(len(m), 8))
    x[:, 0] += d["leave"] * 0.35
    return d, x


def refit(d, x, y, folds, w):
    """Independent row replication and standardized ridge direct solver."""
    delta = []
    for j in range(len(d["day"])):
        use = d["group"] == j
        delta.append(x[use & y].mean(0) - x[use & ~y].mean(0))
    scores = np.empty(len(y))
    for f in folds:
        train = np.repeat(f.train, w[d["day"][f.train]])
        X = np.array(delta)[train]
        sd = np.maximum(np.sqrt((X**2).mean(0)), 1e-8)
        X = X / sd
        b = np.linalg.solve(X.T @ X + np.eye(X.shape[1]) * len(X), X.T @ np.ones(len(X)))
        scores[f.examples] = (x[f.examples] / sd) @ b
    v = group_scores(dict(d, leave=y), scores)
    return np.average(v, weights=w[d["day"]])


def test_disjoint_and_training_scale():
    d, x = fixture()
    p, folds = predict(d, x, minimum=1)
    for f in folds:
        for k in ("caller", "receiver"):
            assert not set(d[k][f.test]) & set(np.r_[d["receiver"][f.train], d["caller"][f.train]])
        assert not set(d["block"][f.train]) & set(d["block"][f.test])
    assert np.isfinite(p).all()
    x[:, 7] = 0
    z, good = differences(x, rows(d), d["leave"][None, :])
    assert good.all() and estimate(z)[0, -1] == 0


def test_resampling_matches_explicit_refit():
    d, x = fixture()
    rng = np.random.default_rng(980)
    p, folds = predict(d, x, minimum=1)
    engine = Evaluation(d, x, folds)
    ones = np.ones(engine.days, int)
    weights = rng.integers(1, 5, size=(8, engine.days))
    flipped = rng.choice([-1, 1], size=(9, engine.days))
    y = shuffled(rng, rows(d), d["leave"], 12)
    np.testing.assert_allclose(engine.within(y), [refit(d, x, label, folds, ones) for label in y])
    np.testing.assert_allclose(
        engine.resample(weights), [refit(d, x, d["leave"], folds, w) for w in weights]
    )
    np.testing.assert_allclose(
        engine.sign_change(flipped),
        [refit(d, x, d["leave"] ^ (z[d["day"][d["group"]]] < 0), folds, ones) for z in flipped],
    )
    np.testing.assert_allclose(group_scores(d, p).mean(), refit(d, x, d["leave"], folds, ones))
    np.testing.assert_allclose(
        fixed_days(d["day"], group_scores(d, p), weights),
        [np.average(group_scores(d, p), weights=w[d["day"]]) for w in weights],
    )


def test_primary_has_no_future_or_pre_samples():
    v = trial(1, 3, 4, "2012-01-01", 2)
    rng = np.random.default_rng(71)
    x = rng.integers(-10000, 10000, size=FS, dtype=np.int16)
    a = windows(v, x)
    x[: v.onset] = 0
    x[v.onset + WINDOW :] = 0
    b = windows(v, x)
    for field in ["primary", "early40", "early100", "timing", "level", "digest"]:
        np.testing.assert_array_equal(a[field], b[field])
    for field in ["before", "first500", "last250"]:
        assert not np.array_equal(a[field], b[field])
