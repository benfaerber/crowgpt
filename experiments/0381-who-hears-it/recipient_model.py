"""Paired linear rule, with one set of crossed folds per recipient pair."""

from voices import w  # isort: skip

import numpy as np


def matrix(x, weight, penalty=1.0):
    """X'WX + sum(w)*penalty*diag(RMS_w(x)**2), excluding empty rows."""
    gram = (x.swapaxes(-1, -2) * weight[..., None, :]) @ x
    i = np.arange(x.shape[-1])
    gram[..., i, i] += penalty * np.maximum(gram[..., i, i], 1e-16 * weight.sum(-1, keepdims=True))
    return gram


def fit(x, weight):
    """Batch mode. Either inputs or weights may be common across draws."""
    x = np.asarray(x, float)
    nz = weight.sum(-1) > 0
    safe = np.where(nz[:, None], weight, 1.0)
    rhs = x.swapaxes(-1, -2) @ safe[..., None]
    result = np.linalg.solve(matrix(x, safe), rhs)[..., 0]
    return result * nz[:, None]


def decisions(t, parts, d, weight=None):
    """d is (comparison, feature) or (draw, comparison, feature)."""
    if weight is None:
        weight = np.ones((1, len(t["pair"])))
    out = np.full((max(1 if d.ndim == 2 else len(d), len(weight)), len(t["pair"])), np.nan)
    for f in parts:
        beta = fit(d[..., f.tr, :], weight[:, f.tr])
        margin = (d[..., f.te, :] @ beta[:, :, None])[..., 0]
        out[:, f.te] = 0.5 + 0.5 * w.sign(margin)
    return out


def on_residual(t, parts, d, cues):
    out = np.full(len(t["pair"]), np.nan)
    for f in parts:
        z = cues[f.tr]
        weights = np.ones(len(z))
        beta = np.linalg.solve(matrix(z, weights, 0.01), z.T @ d[f.tr])
        residual = d - cues @ beta
        coef = fit(residual[f.tr], weights[None, :])[0]
        out[f.te] = 0.5 + 0.5 * w.sign(residual[f.te] @ coef)
    return out


def reversal(t, parts, d):
    """The training Gram and uncentered column scales are unchanged by sign flips."""
    days = len(t["days"])
    response = np.zeros((len(d), days))
    identity = np.eye(days)
    for f in parts:
        x = d[f.tr]
        beta = np.linalg.solve(matrix(x, np.ones(len(x))), x.T @ identity[t["day"][f.tr]])
        response[f.te] = d[f.te] @ beta
    return response


def summarize(t, features, parts):
    d = w.difference(t, features)
    return w.scores(t, decisions(t, parts, d)[0])


def info(a):
    return {"mean": float(a.mean()), "ci": np.quantile(a, [0.025, 0.975]).tolist()}


def draws(t, parts, x, primary, summary, task, rng, n, update):
    matrix = w.weight_matrix(t, parts)
    d = w.difference(t, x)
    duration = w.difference(t, w.measurements(t))
    values, controls = [], []
    unsupported = 0
    if task == "reverse":
        response = reversal(t, parts, d)
        chk = 0.5 + 0.5 * w.sign(response.sum(1))
        test = matrix.any(1)
        np.testing.assert_array_equal(chk[test], primary[test])
    batch = 500 if task == "reverse" else 24
    for i in range(0, n, batch):
        size = min(batch, n - i)
        wt = np.ones((size, len(d)))
        if task == "week":
            count = len(t["weeks"])
            wt = rng.multinomial(count, np.ones(count) / count, size=size)[:, t["week"]]
            y = decisions(t, parts, d, wt)
            v = w.duration(t, parts, duration, wt)
            controls.extend(w.weighted(v, wt, matrix)[0])
        elif task == "shuffle":
            perm = w.reassigned(t, rng, size)
            q = x[perm[:, t["x"]]] - x[perm[:, t["y"]]]
            y = decisions(t, parts, q)
        elif task == "reverse":
            signs = rng.choice([-1, 1], (size, len(t["days"])))
            y = 0.5 + 0.5 * w.sign((signs @ response.T) * signs[:, t["day"]])
        else:
            raise ValueError(task)
        scores, empty = w.weighted(y, wt, matrix)
        values.extend(scores)
        unsupported += int(empty.sum())
        update(i + size, n)
    a = np.array(values)
    assert np.isfinite(a).all() and len(a) == n
    out = info(a) | {"n": n, "missing_pair": unsupported}
    if controls:
        out["duration"] = info(np.asarray(controls))
        out["difference"] = info(a - controls)
    else:
        out["p"] = float((1 + (a >= summary - 1e-12).sum()) / (n + 1))
    return out
