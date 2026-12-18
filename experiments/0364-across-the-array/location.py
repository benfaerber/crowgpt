"""Condition within-file timing on a reproducible arrival-delay difference."""

from arrival import WIDTH  # isort: skip

import numpy as np
from rooks import SECOND, score
from voice import neighbors

EDGES = (24, 72, 144, 320)


def quality(peaks, i, j, level=0.035, stable=True):
    d, q = peaks[:, 0, :, 0], peaks[:, 0, :, 1]
    ok = q >= level
    if stable:
        ok &= (np.abs(peaks[:, 1:, :, 0] - d[:, None]) <= 24).all(1)
    usable = ok[i] & ok[j]
    strength = np.where(usable, np.minimum(q[i], q[j]), -np.inf)
    pair = strength.argmax(1)
    diff = np.abs(d[i, pair] - d[j, pair])
    return np.where(usable.any(1), diff, -1)


def usable(data, i, j, y, lag, delta):
    close = lag <= SECOND
    ok = delta >= 0
    out = {}
    for k, typ in [("repeat", y[i] == y[j]), ("change", y[i] != y[j])]:
        seen = typ & close
        keep = ok & seen
        out[k] = {
            "possible": int(seen.sum()),
            "usable": int(keep.sum()),
            "big": int((keep & (delta >= 144)).sum()),
            "very_big": int((keep & (delta >= 320)).sum()),
            "files": len(set(data["stem"][i[keep]])),
        }
    a, b = out["repeat"], out["change"]
    out["pass"] = bool(
        a["usable"]
        and b["usable"]
        and b["big"]
        and a["big"] / a["usable"] < 0.05
        and 3 * a["big"] / a["usable"] <= b["big"] / b["usable"]
    )
    return out


def same_block(data, i, j):
    return (
        (data["start"][i] // WIDTH == data["start"][j] // WIDTH)
        & data["complete"][i]
        & data["complete"][j]
        & (data["stem"][i] == data["stem"][j])
    )


def condition(files, delta, close, adjust):
    _, ids = np.unique(files, return_inverse=True)
    bins = np.digitize(delta, EDGES)
    cells = ids * (1 + len(EDGES)) + bins if adjust else ids
    denom = np.bincount(cells)
    prop = np.bincount(cells, weights=close) / np.maximum(1, denom)
    return bins, prop[cells]


def graph(v):
    raw = v[..., 0, :, :]
    n = v[..., 1, :, :].diagonal(axis1=-1, axis2=-2)
    denom = np.sqrt(np.maximum(1, n[..., None, :] * n[..., :, None]))
    return np.round(raw / denom, 12)


def breakdown(keep, mate, close, expected):
    out = {}
    for k, test in [("mate", mate), ("other", ~mate)]:
        t = keep & test
        out[k] = {
            "opportunities": int(t.sum()),
            "observed": int(close[t].sum()),
            "expected": float(expected[t].sum()),
        }
    return out


def assess(g, data, y, pairs, delta, draws, weights, adjust=True, minimum=0):
    a, b, _t = pairs
    keep = same_block(data, a, b) & (y[a] != y[b]) & (delta >= minimum)
    i, j, lag = pairs[:, keep]
    ok = data["complete"]
    close = lag <= SECOND
    bins, expected = condition(data["stem"][i], delta[keep], close, adjust)
    days = np.array([s[:8] for s in data["stem"]])
    names, day = np.unique(days, return_inverse=True)
    v = np.zeros((len(names), 2, g.size, g.size))
    np.add.at(v[:, 1], (day[ok], y[ok], y[ok]), 1)
    np.add.at(v[:, 0], (day[i], y[i], y[j]), close - expected)
    v[:, 0] = v[:, 0] + v[:, 0].transpose(0, 2, 1)
    assert abs(v[:, 0].sum()) < 1e-8
    total = v.sum(0)
    primary = graph(total)
    val = float(score(g, primary))
    random = score(g, primary, draws)
    leave = score(g, graph(total[None] - v))
    boot = score(g, graph((weights @ v.reshape(len(v), -1)).reshape(-1, 2, g.size, g.size)))
    links = np.zeros((g.size, g.size), bool)
    for bird, partners in g.partners.items():
        links[bird, list(partners)] = 1
    mate = links[y[i], y[j]]
    return {
        "rank": val,
        "p": (1 + int((random >= val - 1e-12).sum())) / (len(random) + 1),
        "interval": np.quantile(boot, [0.025, 0.975]).tolist(),
        "leave_one_out": leave.tolist(),
        "days": len(names),
        "days_with_mates": len(set(day[i[mate]])),
        "observed_mate_links": len(
            set(zip(np.minimum(y[i[mate]], y[j[mate]]), np.maximum(y[i[mate]], y[j[mate]])))
        ),
        "counts": breakdown(np.ones(len(i), bool), mate, close, expected),
        "bins": [breakdown(bins == k, mate, close, expected) for k in range(len(EDGES) + 1)],
    }


def analyze(g, data, rng, update):
    y = np.array([g.names.index(k) for k in data["name"]])
    a, b, t = pairs = neighbors(data, WIDTH)
    days = len({s[:8] for s in data["stem"]})
    draws = g.relabel(rng, 99999)
    weights = rng.multinomial(days, np.full(days, 1 / days), size=10000)
    out = {"calls": len(y)}
    deltas = {}
    for k, level, stable in (("stable", 0.035, True), ("strong", 0.06, True), ("peak", 0.035, False)):
        d = quality(data["peaks"], a, b, level, stable)
        deltas[k] = d
        out[k] = usable(data, a, b, y, t, d)
    cases = [
        ("primary", "stable", True, 0),
        ("large", "stable", True, 144),
        ("very_large", "stable", True, 320),
        ("unadjusted", "stable", False, 0),
        ("all", None, False, 0),
        ("higher", "strong", True, 0),
        ("no_halves", "peak", True, 0),
    ]
    for j, (name, mode, adjust, min_d) in enumerate(cases):
        d = deltas[mode] if mode else np.zeros(len(a))
        out[name] = assess(g, data, y, pairs, d, draws, weights, adjust, min_d)
        update(j + 1, len(cases))
    return out
