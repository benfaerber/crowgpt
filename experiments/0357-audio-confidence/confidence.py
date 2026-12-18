"""Rank pairs from detector output, without identities, dates or social links as inputs."""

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

sys.path.insert(0, str(HERE.parent / "0356-continuous-rooks"))

import numpy as np
from identities import detected, subset
from sklearn.ensemble import HistGradientBoostingClassifier
from stream import OUT as INPUT
from stream import SECOND, STEP
from switch import cues

OUT = INPUT.parent / HERE.name


def boundary(x, a, b):
    if a >= b or b > len(x) or a < 0:
        raise ValueError("Bad detection boundaries")
    local = x[a:b]
    left = x[max(0, a - 3) : a + 3, 4]
    right = x[max(0, b - 3) : b + 3, 5]
    outer = x[max(0, a - 10) : min(len(x), b + 10)]
    return [
        *local[:, :4].mean(0),
        local[:, 1].min(),
        local[:, 1].std(),
        left.max(),
        right.max(),
        *outer[:, 2:4].max(0),
    ]


def acoustics(part, folder):
    """Keep file edges distinct from known short inter-call margins."""
    shape = np.empty((len(part["stem"]), 12))
    for stem in np.unique(part["stem"]):
        prob = np.load(folder / "posteriors" / (stem + ".npy"), allow_pickle=False)
        ids = np.flatnonzero(part["stem"] == stem)
        a = part["start"][ids] // STEP
        b = (part["end"][ids] + STEP - 1) // STEP
        before = np.clip(a - np.r_[-100, b[:-1]], 0, 100)
        after = np.clip(np.r_[a[1:], len(prob) + 100] - b, 0, 100)
        for k, i in enumerate(ids):
            shape[i] = [*boundary(prob, a[k], b[k]), before[k], after[k]]
    return np.column_stack([part["confidence"], shape])


def certainty(p):
    s = np.sort(p, axis=1)
    entropy = -(p * np.log(np.maximum(p, 1e-20))).sum(1)
    return np.column_stack([s[:, -1], s[:, -1] - s[:, -2], entropy, (p * p).sum(1)])


def ordered(x, i, j):
    return np.column_stack([np.minimum(x[i], x[j]), np.maximum(x[i], x[j])])


def design(part, raw, acoustic, identity=None):
    """One candidate for every change between guesses, even across another call."""
    for k in ("stem", "start", "end"):
        np.testing.assert_array_equal(raw[k], part[k])
    broad, voice = raw["broad"], raw["voice"]
    p = (2 * broad + voice) / 3 if identity is None else identity
    np.testing.assert_allclose(p.sum(1), 1)
    assert (p >= 0).all()
    best = p.argmax(1)
    a, b, _ = raw["pairs"]
    keep = best[a] != best[b]
    i, j, lag = raw["pairs"][:, keep]
    q = raw["switch"][keep]
    assert np.all((part["stem"][i] == part["stem"][j]) & (lag > 0) & (lag <= SECOND))
    event = np.column_stack(
        [
            acoustic,
            certainty(p),
            certainty(broad),
            certainty(voice),
            broad.argmax(1) == voice.argmax(1),
            (broad * voice).sum(1),
        ]
    )
    cols = [
        ordered(event, i, j),
        cues(part, i, j)["both"],
        lag,
        (part["start"][j] - part["end"][i]),
        (p[i] * p[j]).sum(1),
        np.minimum(p[i], p[j]).sum(1),
        np.maximum(p[i, best[j]], p[j, best[i]]),
        np.minimum(p[i, best[j]], p[j, best[i]]),
        q,
    ]
    if identity is not None:
        cols.extend(
            [
                ordered((best == broad.argmax(1))[:, None], i, j),
                ordered((best == voice.argmax(1))[:, None], i, j),
            ]
        )
    x = np.column_stack(cols)
    assert np.isfinite(x).all()
    reliability = part["confidence"] * p.max(1)
    return {
        "features": x,
        "simple": reliability[i] * reliability[j] * q,
        "switch": q,
        "pairs": raw["pairs"][:, keep].T,
        "names": np.column_stack([best[i], best[j]]),
        "date": part["date"][i],
        "stem": part["stem"][i],
        "indices": np.flatnonzero(keep),
    }


def inputs(folder, overrides=None):
    data = detected(folder)
    for year in (2020, 2022):
        part = subset(data, year)
        with np.load(folder / f"blind-{year}.npz", allow_pickle=False) as z:
            raw = dict(z)
        acoustic = acoustics(part, folder)
        view = design(part, raw, acoustic, None if overrides is None else overrides[year])
        yield year, part, raw, view


def join(parts):
    return {key: np.concatenate([p[key] for p in parts]) for key in parts[0]}


def fit(features, truth, target):
    model = HistGradientBoostingClassifier(
        max_iter=80,
        learning_rate=0.07,
        max_leaf_nodes=7,
        max_depth=3,
        min_samples_leaf=15,
        l2_regularization=1,
        early_stopping=False,
        random_state=357,
    )
    model.fit(features, truth)
    return model.predict_proba(target)[:, 1]


def crossfit(view, update):
    p = np.full(len(view["date"]), np.nan)
    days = np.unique(view["date"])
    for i, day in enumerate(days):
        test = view["date"] == day
        p[test] = fit(view["features"][~test], view["right"][~test], view["features"][test])
        update(i + 1, len(days))
    assert np.isfinite(p).all()
    return p


def decile(p, dates):
    mask = np.zeros(len(dates), bool)
    for d in np.unique(dates):
        ids = np.flatnonzero(dates == d)
        highest = ids[np.argsort(-p[ids], kind="stable")[: (len(ids) + 9) // 10]]
        mask[highest] = True
    return mask
