"""Freeze identity and change-of-source predictions without looking at test labels."""

from stream import HERE, OUT, SECOND, roster  # isort: skip

import os
import sys

sys.path[:0] = [str(HERE.parent / "0343-voice-check"), str(HERE.parent / "0350-repeat-or-switch")]
os.environ.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
import numpy as np
from crowgpt.progress import Run
from describe import detected
from rooks import load
from switch import cues, fit
from voice import fit_fold, group_data, neighbors, read

KEYS = {
    "voice": (("ear", "spectrum"), 1.0),
    "broad": (("ear", "spectrum"), 0.05),
    "level": (("mic_level",), 1.0),
    "duration": (("length",), 1.0),
}


def subset(data, year):
    return {k: v[data["year"] == year] for k, v in data.items()}


def fit_names(enrol, y, target, size, keys, margin):
    """Use 0343's solver on a genuinely separate test table."""
    labels = np.r_[y, np.full(len(target["start"]), -1)]
    data = {k: np.concatenate([enrol[k], target[k]]) for k in (*keys, "date")}
    p = np.zeros((len(target["date"]), size))
    for d in np.unique(target["date"]):
        train = np.flatnonzero((enrol["date"] != d) & (enrol["margin"] >= margin * SECOND))
        test = np.flatnonzero(target["date"] == d)
        p[test] = fit_fold(data, labels, train, test + len(y), keys, size)
    np.testing.assert_allclose(p.sum(1), 1)
    return p


def fit_change(source, y, target, pairs):
    a, b, _ = neighbors(source, SECOND)
    i, j, _ = pairs
    return fit(cues(source, a, b)["both"], y[a] != y[b], cues(target, i, j)["both"])


def scores(out, stems, groups):
    enrol = read()
    trials = detected(out)
    assert set(trials["stem"]) <= set(stems)
    run = Run("0356 Assign identities on unseen dates", ["predict"])
    with run.stage("predict") as stage:
        for order, (year, other) in enumerate([(2020, 2022), (2022, 2020)]):
            g = groups[year]
            own, y = group_data(enrol, g, year)
            source, y_other = group_data(enrol, groups[other], other)
            target = subset(trials, year)
            pairs = neighbors(target, SECOND)
            prob = {"pairs": pairs, "switch": fit_change(source, y_other, target, pairs)}
            for k, (model, (keys, minimum)) in enumerate(KEYS.items()):
                prob[model] = fit_names(own, y, target, g.size, keys, minimum)
                stage.update(order * len(KEYS) + k + 1, 2 * len(KEYS))
            np.savez_compressed(
                out / f"blind-{year}.npz",
                **prob,
                stem=target["stem"],
                start=target["start"],
                end=target["end"],
            )


if __name__ == "__main__":
    _, groups = load()
    scores(OUT, roster(), groups)
