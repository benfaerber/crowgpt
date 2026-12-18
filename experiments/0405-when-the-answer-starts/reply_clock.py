"""Score a single clock distribution conditional on each allowed interval."""

from dataclasses import dataclass
from functools import lru_cache

import answer_time as tm
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import minimize

TICK = 10_000
FRACTIONS = (0, 0.25, 0.5, 0.75, 1)


@dataclass(frozen=True)
class Window:
    end_guard: int = 5
    start_guard: int = 0
    last: int = 80
    isolated: bool = False
    local: bool = False


WINDOWS = {
    "main": Window(),
    "start_guard": Window(0, 25),
    "long_guard": Window(10),
    "wide": Window(last=120),
    "isolated": Window(isolated=True),
    "redetected": Window(local=True),
}


def choose(d, c):
    duration = d["local" if c.local else "length"]
    lag = d["lag"]
    mask = (duration >= 5 * TICK) & (duration <= 20 * TICK) & (lag <= c.last * TICK)
    mask &= (lag - duration >= c.end_guard * TICK) & (lag >= c.start_guard * TICK)
    if c.isolated:
        mask &= d["isolated"]
    return (np.stack([duration[mask], lag[mask]]) + TICK // 2) // TICK


@lru_cache(maxsize=32)
def design(c):
    grid = np.arange(c.last + 1)
    knots = np.r_[np.zeros(3), grid[::5], np.full(3, c.last)]
    x = BSpline.design_matrix(grid, knots, k=3).toarray()
    delta = np.diff(np.eye(x.shape[1]), 2, axis=0)
    return x, delta.T @ delta + 0.02 * np.eye(x.shape[1])


@lru_cache(maxsize=64)
def support(c, fraction):
    lengths = np.arange(21)
    shift = np.rint(lengths * fraction).astype(int)
    lag = shift[:, None] + np.arange(c.last + 1)
    mask = (lag >= c.start_guard) & (lag - lengths[:, None] >= c.end_guard) & (lag <= c.last)
    return shift, mask.astype(float)


def objective(coef, x, penalty, mask, amount, counts):
    logf = x @ coef
    density = np.exp(logf - logf.max())
    totals = mask @ density
    reg = penalty @ coef
    value = amount @ (np.log(totals) + logf.max()) - counts @ logf + 0.5 * reg @ coef
    grad = x.T @ (density * (mask.T @ (amount / totals)) - counts) + reg
    return value, grad


def fit(events, c, fraction):
    d, t = events
    if not len(d):
        raise ValueError("No training events")
    x, precision = design(c)
    shift, mask = support(c, fraction)
    ticks = t - shift[d]
    assert np.all(mask[d, ticks])
    counts = np.bincount(ticks, minlength=c.last + 1)
    amount = np.bincount(d, minlength=21)
    result = minimize(
        objective,
        np.zeros(x.shape[1]),
        args=(x, precision, mask, amount, counts),
        jac=True,
        method="L-BFGS-B",
        options={"ftol": 1e-11, "maxiter": 600},
    )
    if not result.success:
        raise ValueError(result.message)
    y = x @ result.x
    return np.exp(y - y.max())


def predict(events, c, fraction, density):
    d, t = events
    shift, mask = support(c, fraction)
    ticks = t - shift[d]
    assert np.all(mask[d, ticks])
    norm = mask @ density
    return np.log2(density[ticks] / norm[d])


def train_model(events, c):
    return [fit(events, c, f) for f in FRACTIONS]


def score(events, c, model):
    x = np.stack([predict(events, c, f, p) for p, f in zip(model, FRACTIONS, strict=True)])
    return (x - x[0]).mean(axis=1)


def check(train, test, labels, c):
    events = {k: choose(s.data, c) for k, s in train.items()}
    # One model per omitted subject set. Test outcomes never inform the fit.
    fits = {}
    table = {}
    for k, s in test.items():
        v = choose(s.data, c)
        z = table[k] = {"n": v.shape[1], "who": s.subject}
        if not z["n"]:
            continue
        omit = tuple(sorted(s.exclude))
        if omit not in fits:
            rows = [events[i] for i, a in train.items() if a.subject not in s.exclude]
            pool = np.hstack(rows)
            fits[omit] = (train_model(pool, c), pool.shape[1])
        model, n = fits[omit]
        gains = score(v, c, model)
        z.update(train=n, gain=float(gains[-1]), profile=gains.tolist())
    out = tm.balanced(table, labels)
    name = "source" if labels is not None else "recipient"

    def by_fraction(i):
        new = {k: dict(z, gain=z["profile"][i]) for k, z in table.items() if "profile" in z}
        return tm.balanced(new, labels)[name]["mean"]

    out["profile"] = [by_fraction(i) for i in range(len(FRACTIONS))]
    if labels is not None and c == WINDOWS["main"]:
        out["passes"] = tm.good(out, 0.01)
    return out


def simulated(rng, n, kind):
    d = rng.integers(5, 21, n) * TICK
    t = rng.normal(30, 6, n) * TICK
    if kind == "finish":
        t += d
    elif kind == "uniform":
        t = rng.uniform(-0.5, 80.5, n) * TICK
    elif kind != "start":
        raise ValueError(kind)
    return choose({"length": d, "lag": np.rint(t / TICK).astype(int) * TICK}, Window())


def validate():
    rng = np.random.default_rng(405)
    out = {}
    for kind in ("start", "finish", "uniform"):
        train = simulated(rng, 30000, kind)
        test = simulated(rng, 30000, kind)
        model = train_model(train, Window())
        out[kind] = score(test, Window(), model).tolist()
    return out
