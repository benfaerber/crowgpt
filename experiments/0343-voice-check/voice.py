"""Identity from one marked clip, separated by day from all enrolment calls."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]

import numpy as np
from rooks import DATA, SECOND, features, score
from sklearn.linear_model import LogisticRegression

OUT = DATA / "experiments" / HERE.name


def read():
    with np.load(OUT / "voices.npz", allow_pickle=False) as archive:
        data = dict(archive)
    assert len(data["row"]) == len(set(data["sha"])) == 6816
    data["date"] = np.array([s[:8] for s in data["stem"]])
    data["year"] = np.array([int(s[:4]) for s in data["stem"]])
    data["mic_level"] = np.column_stack((data["db"], np.eye(4)[data["mic"]], data["channels"]))
    log_duration = np.log((data["end"] - data["start"]) / SECOND)
    data["length"] = np.column_stack([log_duration**i for i in (1, 2, 3)])
    return data


def matrix(block, train, test):
    x = np.asarray(block[train], float)
    sd = np.maximum(1e-7, x.std(0))
    mean = x.mean(0)

    def scaled(a):
        return np.clip((a - mean) / sd, -5, 5) / np.sqrt(a.shape[1])

    return scaled(x), scaled(block[test])


def fit_fold(data, y, train, test, inputs, size):
    """No counts or features of the test set enter the fit."""
    assert not np.intersect1d(data["date"][train], data["date"][test]).size
    blocks = [matrix(data[k], train, test) for k in inputs]
    x_train, x_test = [np.column_stack(pair) for pair in zip(*blocks)]
    weights = 1 / np.sqrt(np.bincount(y[train])[y[train]])
    weights /= weights.mean()
    model = LogisticRegression(C=10, max_iter=800, solver="lbfgs")
    model.fit(x_train, y[train], sample_weight=weights)
    assert model.n_iter_.max() < model.max_iter
    prob = np.zeros((len(test), size))
    prob[:, model.classes_] = model.predict_proba(x_test)
    return prob


def crossfit(data, y, size, inputs=("ear", "spectrum"), seconds=1):
    prob = np.zeros((len(y), size))
    trained = np.zeros(len(y), bool)
    eligible = data["margin"] >= seconds * SECOND
    if "background_ear" in inputs:
        eligible &= data["quiet"] >= 0
    for d in np.unique(data["date"]):
        train = np.flatnonzero(eligible & (data["date"] != d))
        test = np.flatnonzero(data["date"] == d)
        trained[test] = np.isin(y[test], y[train])
        prob[test] = fit_fold(data, y, train, test, inputs, size)
    np.testing.assert_allclose(prob.sum(1), 1)
    return prob, trained


def neighbors(data, limit=12 * SECOND):
    """Eligible pairs use timestamps only. Include repeated labels of a single bird."""
    times = data["start"]
    files = data["stem"]
    result = []
    for i, t in enumerate(times):
        j = i + 1
        while j < len(times) and files[i] == files[j] and times[j] - t <= limit:
            assert times[j] > t
            result.append((i, j, times[j] - t))
            j += 1
    return np.array(result, dtype=int).reshape(-1, 3).T


def counts(g, pairs, labels, keep):
    """From estimated identities on the time line. Drop same-identity combinations."""
    n = np.bincount(labels[keep], minlength=g.size)
    i, j, lag = pairs
    valid = keep[i] & keep[j] & (labels[i] != labels[j])

    def tally(mask):
        ids = labels[i[mask]] * g.size + labels[j[mask]]
        m = np.bincount(ids, minlength=g.size**2).reshape(g.size, g.size)
        return m + m.T

    return np.stack([np.diag(n), tally(valid & (lag <= SECOND)), tally(valid & (lag > 2 * SECOND))])


def network(g, matrices):
    xs = features(matrices)
    first = xs[0].copy()
    np.fill_diagonal(first, -np.inf)
    best = 0
    unique = 0
    for i, mates in g.partners.items():
        top = np.flatnonzero(first[i] == first[i].max())
        if len(top) == 1:
            unique += 1
            best += int(top[0] in mates)
    return {
        "calls": int(matrices[0].trace()),
        "links": int(matrices[1].sum() // 2),
        "rank": score(g, xs).tolist(),
        "any_sex_first": best,
        "any_sex_unique": unique,
        "paired_birds": len(g.partners),
        "first_fractional": float(score(g, first, first=True, match_sex=False)),
    }


def group_data(data, g, year):
    part = {k: v[data["year"] == year] for k, v in data.items()}
    y = np.array([g.names.index(k) for k in part["name"]])
    return part, y


def performance(g, data, y, pairs, prob, trained, keep):
    predicted = prob.argmax(1)
    correct = (predicted == y) & keep
    i, j, lag = pairs
    close = (lag <= SECOND) & keep[i] & keep[j]
    switches = close & (y[i] != y[j])
    pred_sw = close & (predicted[i] != predicted[j])
    both = correct[i] & correct[j]
    partner = np.zeros((g.size, g.size), bool)
    for bird, mates in g.partners.items():
        partner[bird, list(mates)] = True
    real = close & partner[y[i], y[j]]
    guess = close & partner[predicted[i], predicted[j]]
    by_bird = []
    for bird in range(g.size):
        test = (bird == y) & keep
        by_bird.append([int(test.sum()), int((correct & test).sum()), int((trained & test).sum())])
    summary = {
        "fraction_right": float(correct.sum() / keep.sum()),
        "untrained": int((keep & ~trained).sum()),
        "balanced_recall": float(np.mean([v / n for n, v, _ in by_bird if n])),
        "by_bird": by_bird,
        "by_date": [
            [int((keep & (data["date"] == d)).sum()), int((correct & (data["date"] == d)).sum())]
            for d in np.unique(data["date"])
        ],
        "switches": int(switches.sum()),
        "both_right": int((both & switches).sum()),
        "mate_switches": int(real.sum()),
        "mates_both_right": int((both & real).sum()),
        "pred_switches": int(pred_sw.sum()),
        "false_switches": int((pred_sw & ~switches).sum()),
        "pred_mates": int(guess.sum()),
        "pred_mates_repeat": int((guess & ~switches).sum()),
        "pred_mates_other": int((guess & switches & ~real).sum()),
    }
    summary.update(network(g, counts(g, pairs, predicted, keep)))
    return summary
