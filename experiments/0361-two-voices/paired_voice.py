"""Whole-pair scoring and a same-recording forced choice with one caller fixed."""

import itertools
from collections import defaultdict

import numpy as np


def best(p):
    return np.sort(np.argsort(-p, axis=1, kind="stable")[:, :2], axis=1)


def counts(p, truth):
    top = best(p)
    return (top[:, :, None] == truth[:, None, :]).any(2).sum(1)


def summarize(values, days, subset):
    data = values[subset]
    d = days[subset]
    if not len(data):
        return {"n": 0}
    return {
        "n": len(data),
        "days": len(set(d)),
        "hits": np.bincount(data, minlength=3).tolist(),
        "exact": float((data == 2).mean()),
        "at_least_one": float((data >= 1).mean()),
        "by_day": float(np.mean([(data[d == v] == 2).mean() for v in sorted(set(d))])),
    }


def shared(g, part, pred, mode="all", selector=None, substitute=None):
    """Swap the nonshared labels between two clips with one common voice."""
    truth = part["names"]
    strata = defaultdict(list)
    for i, (row, stem) in enumerate(zip(truth, part["stem"])):
        for a, b in (row, row[::-1]):
            strata[a, stem].append((i, b))
    rows = []
    for (a, stem), members in strata.items():
        for (i, b), (j, c) in itertools.combinations(members, 2):
            if b == c:
                continue
            if mode == "same_sex" and g.sex[b] != g.sex[c]:
                continue
            if mode == "same_mic" and part["mic"][i] != part["mic"][j]:
                continue
            if selector is not None and not selector(a, i, j, b, c):
                continue
            rows.append((a, stem, i, j, b, c))
    if not rows:
        return {"comparisons": 0}
    a, stem, i, j, b, c = map(np.array, zip(*rows))
    birds, bi = np.unique(a, return_inverse=True)
    _, fi = np.unique(np.stack([a, stem], axis=1), axis=0, return_inverse=True)
    day = np.array([s[:8] for s in stem])
    w1 = 1 / np.bincount(fi)[fi]
    w = w1 / np.bincount(bi, w1)[bi]
    np.testing.assert_allclose(np.bincount(bi, w), 1)
    out = {
        "comparisons": len(a),
        "focals": len(birds),
        "strata": int(fi.max() + 1),
        "dates": len(set(day)),
        "clips": len(set(i) | set(j)),
    }
    for k, p in pred.items():
        logp = np.log(np.maximum(p, 1e-20))
        l, r = (
            (i, j)
            if not substitute or k not in substitute
            else (substitute[k][a, i], substitute[k][a, j])
        )
        gain = (logp[l, b] - logp[l, c]) - (logp[r, b] - logp[r, c])
        wins = 0.5 + 0.5 * np.sign(gain)
        per_bird = np.bincount(bi, w * wins)
        out[k] = float(per_bird.mean())
        if k == "voice":
            out["above_half"] = int((per_bird > 0.5).sum())
            out["by_bird"] = per_bird.tolist()
    return out


def shuffle(p, truth, day, rng, draws):
    top = best(p)
    null = np.zeros(draws)
    for d in np.unique(day):
        a = top[day == d]
        b = truth[day == d]
        perm = rng.random((draws, len(a))).argsort(1)
        null += np.all(a == b[perm], axis=2).mean(1)
    return null


def masks(part, g, covered):
    n = part["names"]
    mate = np.array([b in g.partners.get(a, ()) for a, b in n])
    same = np.array([g.sex[b] == g.sex[a] for a, b in n])
    heard = np.take_along_axis(covered, n, axis=1).all(1)
    return {
        "all": np.ones(len(n), bool),
        "both_trained": heard,
        "mate": mate,
        "other": ~mate,
        "same_sex": same,
        "opposite_sex": ~same,
        "isolated": part["margin"] >= 300000,
    }
