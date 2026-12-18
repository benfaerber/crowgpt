"""Conditional log scores for competing timing references, normalized by duration."""

from swaps import HORIZON, Pair, weights  # isort: skip

import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import minimize

STEP = 10_000
LAST = HORIZON // STEP
GRID = np.arange(LAST + 1)
KNOTS = np.r_[np.zeros(3), GRID[::5], np.full(3, LAST)]
DESIGN = BSpline.design_matrix(GRID, KNOTS, k=3).toarray()
DELTA = np.diff(np.eye(DESIGN.shape[1]), 2, axis=0)
PRECISION = DELTA.T @ DELTA + 0.02 * np.eye(DESIGN.shape[1])
ANCHORS = (0, 0.25, 0.5, 0.75, 1)


def table(cases, guard):
    d = np.rint(np.array([r.d for r in cases]) / STEP).astype(int)
    gap = np.minimum(LAST - d, np.rint(np.array([r.gap for r in cases]) / STEP).astype(int))
    assert np.all((gap >= guard // STEP) & (gap + d <= LAST))
    return d, gap


def reference(alpha, guard):
    # alpha = 0 gives L. alpha = 1 gives G.
    shift = np.rint((1 - alpha) * GRID).astype(int)
    ticks = GRID[None, :] - shift[:, None]
    return shift, ((ticks >= guard // STEP) & (ticks + GRID[:, None] <= LAST)).astype(float)


def objective(coef, amount, windows, counts):
    logf = DESIGN @ coef
    z = logf.max()
    density = np.exp(logf - z)
    totals = windows @ density
    regular = PRECISION @ coef
    nll = amount @ (np.log(totals) + z) - counts @ logf + 0.5 * regular @ coef
    grad = DESIGN.T @ (density * (windows.T @ (amount / totals)) - counts) + regular
    return nll, grad


def estimate(d, g, alpha, guard):
    if len(d) == 0:
        raise ValueError("No training events")
    shift, mask = reference(alpha, guard)
    values, amount = np.unique(d, return_counts=True)
    counts = np.bincount(shift[d] + g, minlength=LAST + 1)
    opt = minimize(
        objective,
        np.zeros(DESIGN.shape[1]),
        args=(amount, mask[values], counts),
        method="L-BFGS-B",
        jac=True,
        options={"ftol": 1e-11, "maxiter": 600},
    )
    if not opt.success:
        raise ValueError(opt.message)
    v = DESIGN @ opt.x
    return np.exp(v - v.max())


def evaluate(d, g, f, alpha, guard):
    shift, mask = reference(alpha, guard)
    t = shift[d] + g
    assert np.all(mask[d, t])
    return np.log2(f[t] / (mask[d] @ f))


def predict(cases, guard=50000, other=False):
    d, g = table(cases, guard)
    days = np.array([r.date for r in cases])
    years = np.array([s[:4] for s in days])
    out = np.full((len(cases), len(ANCHORS)), np.nan)
    for date in np.unique(years if other else days):
        if other:
            train = years != date
            test = years == date
        else:
            test = days == date
            train = (years == date[:4]) & ~test
        assert not set(days[train]) & set(days[test])
        for j, alpha in enumerate(ANCHORS):
            f = estimate(d[train], g[train], alpha, guard)
            out[test, j] = evaluate(d[test], g[test], f, alpha, guard)
    assert np.isfinite(out).all()
    return out


def summary(cases, logp, rng):
    dates, idx = np.unique([r.date for r in cases], return_inverse=True)
    gain = logp - logp[:, [0]]
    total = np.zeros((len(dates), len(ANCHORS)))
    np.add.at(total, idx, gain)
    count = np.bincount(idx)
    daily = total / count[:, None]
    w = weights(dates, rng)
    boot = (w @ total) / (w @ count)[:, None]
    return {
        "n": len(cases),
        "dates": len(dates),
        "mean_log2": logp.mean(0).tolist(),
        "gain": gain.mean(0).tolist(),
        "interval": np.quantile(boot, [0.025, 0.975], axis=0).T.tolist(),
        "per_day": daily[:, -1].tolist(),
        "daily_gain": float(daily[:, -1].mean()),
        "days_for_finish": int((daily[:, -1] > 0).sum()),
    }


def simulated(rng, kind):
    # Ten dates of exchanges from one artificial ordered pair, same selection
    # in all cases. Reject the entire draw outside the observation window.
    out = []
    for day in range(10):
        for _ in range(30):
            while True:
                d = rng.integers(100000, 650001)
                if kind == "start":
                    gap = round(rng.normal(480000, 130000)) - d
                elif kind == "finish":
                    gap = round(rng.normal(210000, 80000))
                elif kind == "uniform":
                    gap = rng.integers(0, HORIZON + 1)
                else:
                    raise ValueError(kind)
                if gap >= 50000 and d + gap <= HORIZON:
                    break
            out.append(Pair(f"200001{day + 1:02d}", "x", "y", int(d), int(gap), 100000, False))
    return out
