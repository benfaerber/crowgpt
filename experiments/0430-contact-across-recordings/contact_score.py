"""Hold T groups and call variants apart, retaining all possible identities."""

from itertools import permutations

import contact_voice as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from sklearn.model_selection import StratifiedKFold

MAIN = ("ear", "spectrum")
METHODS = {
    "voice": MAIN,
    "spectrum": ("spectrum",),
    "ear": ("ear",),
    "length": ("length",),
    "level": ("level",),
    "published": ("published",),
    "low": ("low",),
    "start": ("start_ear", "start_spectrum"),
    "end": ("end_ear", "end_spectrum"),
}


def classify(data, train, test, inputs=MAIN, mixed=False):
    a = np.flatnonzero(train)
    b = np.flatnonzero(test)
    assert len(a) > 0 and len(b) > 0 and not np.intersect1d(a, b).size
    assert not np.intersect1d(data["hash"][a], data["hash"][b]).size
    if mixed:
        # Explicit within-T diagnostics. Leave the estimator unchanged.
        data = {**data, "date": train.astype(int)}
    return cv.voice.fit_fold(data, data["y"], a, b, inputs, len(np.unique(data["y"])))


def exact_assignment(score):
    n = len(score)
    assert score.shape == (n, n)
    labels = np.array(list(permutations(range(n))))
    diff = score[np.arange(n), labels].mean(1)
    obs = np.trace(score) / n
    as_high = int(np.sum(diff >= obs - 1e-12))
    return {
        "orders": len(diff),
        "at_least": as_high,
        "p": as_high / len(diff),
        "expected": float(diff.mean()),
    }


def bundle(scores, order, ids):
    restricted = scores[:, ids]
    first = order[np.argmax(scores, axis=1)]
    r, c = linear_sum_assignment(-restricted)
    assert np.array_equal(r, np.arange(len(ids)))
    return {
        "first": first.tolist(),
        "first_n": int((first == order[ids]).sum()),
        "one_to_one": order[ids][c].tolist(),
        "one_to_one_n": int((r == c).sum()),
    }


def summary(y, prob, choices, keep=None):
    """Rows are the true identities. Keep every enrolled competitor."""
    if keep is None:
        keep = np.ones(len(y), bool)
    y = y[keep]
    prob = prob[keep]
    birds = np.unique(y)
    available = np.intersect1d(birds, choices)
    ix = np.searchsorted(choices, available)
    assert np.all(np.isin(prob.argmax(1), choices))
    avg = np.stack([prob[y == b][:, choices].mean(0) for b in available])
    options = prob[:, choices]
    ranks = options[:, None, :] - prob[:, available, None]
    win = ((ranks < -1e-12) + 0.5 * (np.abs(ranks) <= 1e-12)).sum(2)
    win = (win - 0.5) / (len(choices) - 1)
    accuracy = []
    hits = []
    better = []
    predicted = prob.argmax(1)
    for j, b in enumerate(available):
        mask = y == b
        accuracy.append([(predicted[mask] == p).mean() for p in available])
        hits.append(int((predicted[mask] == b).sum()))
        better.append(float(win[mask, j].mean()))
    ac = np.array(accuracy)
    base = y == predicted
    present = np.isin(y, choices)
    return {
        "choices": choices.tolist(),
        "actual": available.tolist(),
        "unknown": np.setdiff1d(y, choices).tolist(),
        "n": len(y),
        "known_n": int(present.sum()),
        "per_bird": [int((y == b).sum()) for b in available],
        "hits": hits,
        "mean": float(ac.trace() / len(available)),
        "mean_with_missing": float(ac.trace() / len(birds)),
        "micro": float(base[present].mean()),
        "all_micro": float(base.mean()),
        "rank_fraction": float(np.mean(better)),
        "reassign": exact_assignment(ac),
        "bundle": bundle(avg, choices, ix),
    }


def main_groups(data):
    y, t, m = data["y"], data["date"], data["noisy"]
    return np.intersect1d(y[(t == 5) & ~m], y[(t == 6) & ~m])


def main_transfer(data, reverse=False):
    y, t, m = data["y"], data["date"], data["noisy"]
    ids = main_groups(data)
    assert len(ids) == 6
    base = np.isin(y, ids) & ~m
    a, b = (6, 5) if reverse else (5, 6)
    train = base & (t == a)
    test = base & (t == b)
    return {
        name: summary(y[test], classify(data, train, test, inputs), ids)
        for name, inputs in METHODS.items()
    }


def held(data):
    y, t, m = data["y"], data["date"], data["noisy"]
    rows = {}
    for label in np.unique(t):
        train = (t != label) & ~m
        test = (t == label) & ~m
        p = classify(data, train, test)
        rows[str(label)] = summary(y[test], p, np.unique(y[train]))
    return rows


def mixed(data):
    y, t, m = data["y"], data["date"], data["noisy"]
    ids = main_groups(data)
    mask = np.isin(y, ids) & ~m & (t != 7)
    idx = np.flatnonzero(mask)
    prob = np.zeros((len(y), len(np.unique(y))))
    full = np.zeros(len(y), int)
    split = StratifiedKFold(n_splits=5, shuffle=True, random_state=430)
    for ia, ib in split.split(idx, y[idx]):
        train = np.isin(np.arange(len(y)), idx[ia])
        test = np.isin(np.arange(len(y)), idx[ib])
        prob[test] = classify(data, train, test, mixed=True)
        full[test] += 1
    assert np.array_equal(mask.astype(int), full)
    return summary(y[mask], prob[mask], ids)


def variants(data, same=False, four=False):
    y, t, m = data["y"], data["date"], data["noisy"]
    train = ~m & ((t == 5) if same else (t != 5))
    joint = np.intersect1d(y[(t == 5) & m], y[(t == 5) & ~m])
    assert len(joint) == 4
    if four:
        train &= np.isin(y, joint)
    ids = np.unique(y[train])
    test = (t == 5) & ~train
    known = np.isin(y[test], joint)
    out = {}
    for name, inputs in METHODS.items():
        p = classify(data, train, test, inputs, mixed=same)
        noise = m[test]
        r = summary(y[test], p, ids, known & noise)
        info = {"noisy": r}
        if not four:
            info["all_noisy"] = summary(y[test], p, ids, noise)
        if not same:
            info["harmonic"] = summary(y[test], p, ids, known & ~noise)
        out[name] = info
    return out
