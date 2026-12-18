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

sys.path[:0] = [str(HERE.parent / "0369-find-two-voices")]


from twotimes import Collection  # isort: skip

from itertools import combinations

import numpy as np
from confidence import acoustics, certainty, fit, ordered
from held import archive
from identities import detected, subset
from rooks import DATA, SECOND
from switch import cues

OUT = DATA / "experiments" / HERE.name


def dest(batch: Collection):
    return OUT / batch.dest.name


def read_single(batch, y):
    return archive(batch.previous / f"blind-{y}.npz")


def normal(p):
    return p / p.sum(axis=1, keepdims=True).clip(1e-20)


def choose(p, k):
    return np.argsort(-p, axis=1, kind="stable")[:, :k]


def narrow_features(scores, idx, names):
    cols = []
    for a in scores:
        value = a[idx, names]
        peak = a.max(1)[idx]
        cols.extend([value, peak, peak - value, (a[idx] > value[:, None]).sum(1)])
    return np.column_stack(cols)


def ordered_pair(a, b):
    return np.column_stack([np.minimum(a, b), np.maximum(a, b)])


def nomination(stems, event, features, first, second=None):
    if second is None:
        second = np.full(len(first), -1)
    assert len(first) == len(second) == len(features) == len(event)
    if not np.isfinite(features).all():
        raise ValueError("Nonfinite predictor")
    return {"event": event, "stem": stems[event], "features": features, "first": first, "second": second}


def singles(part, raw, acoustic):
    broad = (2 * raw["broad"] + raw["voice"]) / 3
    prob = 0.5 * broad + 0.25 * normal(raw["mixed"]) + 0.25 * normal(raw["alone"])
    np.testing.assert_allclose(prob.sum(1), 1, atol=1e-6)
    scores = [prob, raw["broad"], raw["voice"], raw["mixed"], raw["alone"]]
    common = np.column_stack(
        [
            acoustic,
            part["end"] - part["start"],
            certainty(prob),
            certainty(broad),
            (broad * normal(raw["mixed"])).sum(1),
        ]
    )
    best = choose(prob, 3)
    index = np.repeat(np.arange(len(best)), 3)
    name = best.ravel()
    small = narrow_features(scores, index, name)
    features = np.column_stack([common[index], small])
    single = nomination(part["stem"], index, features, name)

    i, j, lag = raw["pairs"]
    assert np.all(part["stem"][i] == part["stem"][j]) and np.all(lag <= SECOND)
    assert np.all(part["start"][j] - part["start"][i] == lag)
    # The change detector's fitted output itself is omitted. Re-use its raw cues.
    overall = np.column_stack(
        [
            ordered(common, i, j),
            cues(part, i, j)["both"],
            lag,
            part["start"][j] - part["end"][i],
            (prob[i] * prob[j]).sum(1),
            np.minimum(prob[i], prob[j]).sum(1),
        ]
    )
    event, u, v = np.where(best[i, :, None] != best[j, None, :])
    a, b = i[event], j[event]
    left, right = best[a, u], best[b, v]
    swap = ordered_pair(prob[a, right], prob[b, left])
    chosen = ordered_pair(small[3 * a + u], small[3 * b + v])
    x = np.column_stack(
        [overall[event], chosen, swap, prob[a, left] * prob[b, right], prob[a, right] * prob[b, left]]
    )
    changes = nomination(part["stem"][i], event, x, left, right)
    return single, changes


def overlaps(raw):
    d = raw["mixed"]
    f = raw["alone"]
    best = choose(d, 4)
    z = np.take_along_axis(d, best, 1)
    ranks = np.array(list(combinations(range(4), 2)))
    n = np.repeat(np.arange(len(best)), len(ranks))
    a, b = best[:, ranks].reshape(-1, 2).T
    common = np.column_stack(
        [
            raw["peak"],
            raw["end"] - raw["start"],
            z,
            z[:, 1] - z[:, 2],
            d.sum(1),
            f.max(1),
            f.sum(1),
            (d * f).sum(1),
        ]
    )
    l, r = [narrow_features([d, f], n, k) for k in [a, b]]
    x = np.column_stack(
        [
            common[n],
            ordered_pair(l, r),
            d[n, a] * d[n, b],
            f[n, a] * f[n, b],
            d[n, a] * d[n, b] * raw["peak"][n],
        ]
    )
    return nomination(raw["stem"], n, x, np.minimum(a, b), np.maximum(a, b))


def proposals(batch, y):
    part = subset(detected(batch.previous), y)
    raw = read_single(batch, y)
    more = archive(dest(batch) / f"scores-{y}.npz")
    for k in ("stem", "start", "end"):
        np.testing.assert_array_equal(part[k], raw[k])
        np.testing.assert_array_equal(raw[k], more[k])
    single, change = singles(part, {**raw, **more}, acoustics(part, batch.previous))
    pair = overlaps(archive(batch.dest / f"blind-{y}.npz"))
    return {"single": single, "change": change, "overlap": pair}


def weight(event, p):
    return p / np.maximum(1, np.bincount(event, p)[event])


def calibrate(train, outcomes, test):
    p = fit(train["features"], outcomes, test["features"])
    keep = {k: v for k, v in test.items() if k != "features"}
    keep["weight"] = weight(keep["event"], p)
    return keep
