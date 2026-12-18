"""Fit single-voice models and evaluate on every view of a group, without its labels."""

from double import OUT  # isort: skip

import numpy as np
from crowgpt.progress import Run
from identities import fit_names
from rooks import load
from voice import group_data, read


def take(data, year):
    use = np.char.startswith(data["stem"], str(year))
    return {k: v[use] for k, v in data.items()}


def multi(part):
    # Only real channels, including repeat views when a clip is short.
    ix, mic, view = np.where(
        (np.arange(4)[None, :, None] < part["channels"][:, None, None]) & np.ones((1, 1, 3), bool)
    )
    data = {k: part[k][ix] for k in ("date", "start")}
    data.update({k: part["multi_" + k][ix, mic, view] for k in ("ear", "spectrum")})
    return data, ix, mic, view


def scores(g, part, source, y, update):
    all_views, ix, mic, view = multi(part)
    prob = fit_names(source, y, all_views, g.size, ("ear", "spectrum"), 0.05)
    main = prob[(mic == part["mic"][ix]) & (view == 0)]
    assert len(main) == len(part["start"])
    s = np.zeros_like(main)
    np.add.at(s, ix, prob)
    result = {"voice": main, "multiview": s / np.bincount(ix)[:, None]}
    update(1)
    for i, (k, keys, margin) in enumerate(
        [
            ("isolated", ("ear", "spectrum"), 1),
            ("level", ("mic_level",), 0.05),
            ("duration", ("length",), 0.05),
            ("background", ("background_ear", "background_spectrum"), 0.05),
        ]
    ):
        result[k] = fit_names(source, y, part, g.size, keys, margin)
        update(i + 2)
    return result


def main():
    data = read()
    _, groups = load()
    with np.load(OUT / "features.npz", allow_pickle=False) as z:
        raw = dict(z)
    run = Run("0361 Predict two names with single voice models", ["classification"])
    with run.stage("classification") as stage:
        for j, year in enumerate((2020, 2022)):
            g = groups[year]
            part = take(raw, year)
            del part["names"]
            train, y = group_data(data, g, year)
            assert np.all(train["quiet"] >= 0) and np.all(part["quiet"] >= 0)
            predictions = scores(g, part, train, y, lambda k, j=j: stage.update(j * 5 + k, 10))
            covered = np.stack([np.isin(np.arange(g.size), y[train["date"] != d]) for d in part["date"]])
            np.savez_compressed(OUT / f"pred-{year}.npz", **predictions, covered=covered)


if __name__ == "__main__":
    main()
