"""Fit a direction from matched within-female differences in the other colony."""

from itertools import product

import call_center as cc
import numpy as np
from scipy.optimize import linear_sum_assignment, minimize
from scipy.special import expit

nc = cc.nc
METHODS = {
    "center": ("clip_ear", "clip_spec", "texture"),
    "clip": ("clip_ear", "clip_spec"),
    "spectrum": ("clip_spec",),
    "ear": ("clip_ear",),
    "texture": ("texture",),
    "full": ("ear", "spectrum"),
    "length": ("length",),
    "level": ("amp",),
    "both": ("length", "amp"),
    "background": ("background_ear", "background_spectrum", "bg_texture"),
}


def match_set(d, cell, dt=50000, db=3.0, unique=False):
    a, b = cell.a, cell.b
    dur = d["end"] - d["start"]
    delta = abs(dur[a, None] - dur[None, b]) / dt
    height = abs(d["received"][a, None] - d["received"][None, b]) / db
    ok = (delta <= 1) & (height <= 1) & (d["mic"][a, None] == d["mic"][None, b])
    if unique:
        # Maximize cardinality first. Each legal assignment has cost <=2.
        cost = np.where(ok, delta + height, 2 * min(len(a), len(b)) + 1.0)
        i, j = linear_sum_assignment(cost)
        keep = ok[i, j]
        i, j = i[keep], j[keep]
    else:
        i, j = np.where(ok)
    return np.column_stack((a[i], b[j]))


def pair_groups(d, label, year, **opts):
    rows = {}
    for c in nc.groups(d, label):
        if c.year != year:
            continue
        p = match_set(d, c, **opts)
        if len(p):
            rows.setdefault(c.name, []).append(p)
    return {k: np.concatenate(v) for k, v in sorted(rows.items())}


def arrays(d, train, test, method):
    a = np.unique(np.concatenate(list(train.values())))
    b = np.unique(np.concatenate(list(test.values())))
    for k in ("stem", "name", "date", "sha"):
        assert not set(d[k][a]) & set(d[k][b])
    parts = [cc.nm.voice.matrix(d[k], a, b) for k in METHODS[method]]
    x, z = [np.column_stack(p) for p in zip(*parts)]
    assert np.isfinite(x).all() and np.isfinite(z).all()

    def delta(ids, v, labels):
        pairs = np.searchsorted(ids, np.concatenate(list(labels.values())))
        return v[pairs[:, 0]] - v[pairs[:, 1]]

    weights = np.concatenate([np.full(len(p), len(a) / (len(train) * len(p))) for p in train.values()])
    return delta(a, x, train), delta(b, z, test), weights


def fit(x, w, sign):
    """Same logistic objective as fitting positive differences and negative reversals at half weight."""

    def loss(coef):
        arg = -sign * (x @ coef)
        return w @ np.logaddexp(0, arg) + 0.05 * (coef @ coef), x.T @ (
            -sign * w * expit(arg)
        ) + 0.1 * coef

    q = minimize(
        loss,
        np.zeros(x.shape[1]),
        jac=True,
        method="L-BFGS-B",
        options={"maxiter": 600, "ftol": 1e-12, "gtol": 1e-8},
    )
    assert q.success
    return q.x


def support(p):
    return [len(np.unique(p[:, j])) for j in (0, 1)]


def evaluate(
    d,
    method="center",
    label="selected",
    permutations=False,
    stage=None,
    train_unique=None,
    test_unique=None,
    **opts,
):
    layers = {}
    who = set()
    for y in (2020, 2022):
        train = pair_groups(
            d,
            "expanded",
            2022 if y == 2020 else 2020,
            **(opts if train_unique is None else {**opts, "unique": train_unique}),
        )
        test = pair_groups(
            d, label, y, **(opts if test_unique is None else {**opts, "unique": test_unique})
        )
        if not train or not test:
            continue
        who.update(train)
        who.update(test)
        layers[y] = (train, test)
    if not layers:
        return {"birds": 0}
    who = sorted(who)
    n = len(who)
    swaps = np.asarray(list(product((1, -1), repeat=n))) if permutations else np.ones((1, n), int)
    rows = []
    totals = []
    by = {}
    done = 0
    steps = sum(2 ** len(train) if permutations else 1 for train, _ in layers.values())
    for y, (train, test) in layers.items():
        x, z, w = arrays(d, train, test, method)
        indices = [who.index(k) for k in train]
        keys, ix = np.unique(swaps[:, indices], axis=0, return_inverse=True)
        scores = []
        for signs in keys:
            sign = np.repeat(signs, [len(p) for p in train.values()])
            coef = fit(x, w, sign)
            predictions = cc.nm.ri.win(z @ coef)
            end = np.cumsum([len(p) for p in test.values()])[:-1]
            scores.append([v.mean() for v in np.split(predictions, end)])
            done += 1
            if stage:
                stage.update(done, steps)
        value = 0.5 + (np.array(scores)[ix] - 0.5) * swaps[:, [who.index(k) for k in test]]
        by[str(y)] = {
            "train_pairs": len(w),
            "train_clips": round(sum(w)),
            "train_birds": len(train),
        }
        votes = []
        for j, (name, p) in enumerate(test.items()):
            cases, controls = support(p)
            valid = min(cases, controls) >= 5
            rows.append(
                {
                    "year": y,
                    "bird": who.index(name),
                    "selected": cases,
                    "controls": controls,
                    "pairs": len(p),
                    "rank": float(value[0, j]),
                    "enough": valid,
                }
            )
            if valid:
                totals.append(value[:, j])
                votes.append(value[0, j])
        by[str(y)].update({"birds": len(votes), "rank": float(np.mean(votes)) if votes else None})
    stats = {
        "birds": len(totals),
        "rows": rows,
        "all": float(np.mean([r["rank"] for r in rows])),
        "colonies": by,
        "pairs": sum(r["pairs"] for r in rows if r["enough"]),
    }
    if totals:
        avg = np.mean(totals, axis=0)
        stats["rank"] = float(avg[0])
        if permutations:
            assert abs(avg[0] - avg[-1]) < 1e-7
            high = int((abs(avg - 0.5) >= abs(avg[0] - 0.5) - 1e-10).sum())
            stats.update(
                {
                    "p": high / len(avg),
                    "as_far": high,
                    "patterns": len(avg),
                    "expected": float(avg.mean()),
                }
            )
    return stats


def data():
    d = cc.load()
    d["amp"] = d["received"][:, None]
    return d
