"""Hold out whole dates before selecting any isolated training voice."""

from wavebank import OUT, restore, tables  # isort: skip

import numpy as np
import torch
from crowgpt.progress import Run
from mixtures import STEPS, Batch, Listener, fit, predict
from rooks import load
from stream import folds, roster

MODES = ("mixed", "alone")


def reload_model(path, size):
    model = Listener(size)
    model.load_state_dict(torch.load(path, weights_only=True, map_location="cpu"))
    return model.eval()


def fold_arrays(solo, group, year):
    part = folds(roster())
    return tuple(
        np.array([part[s] if s.startswith(str(year)) else -1 for s in data["stem"]])
        for data in (solo, group)
    )


def fit_year(g, year, solo, group, waves, overlaps, stage, offset):
    sf, gf = fold_arrays(solo, group, year)
    labels = np.array([g.names.index(k) if k in g.names else -1 for k in solo["name"]])
    assert ((sf >= 0) == (labels >= 0)).all()
    results = {}
    for idx, mode in enumerate(MODES):
        top = np.zeros((len(sf), g.size))
        pair = np.zeros((len(gf), g.size))
        covered = np.zeros((len(gf), g.size), bool)
        for fold in range(4):
            train = (sf != fold) & (sf >= 0)
            test = np.flatnonzero(sf == fold)
            group_test = np.flatnonzero(gf == fold)
            dates = {s[:8] for s in solo["stem"][train]}
            assert not dates & {s[:8] for s in solo["stem"][test]}
            assert not dates & {s[:8] for s in group["stem"][group_test]}
            covered[group_test] = np.isin(np.arange(g.size), labels[train])
            progress_start = (offset + 4 * idx + fold) * STEPS

            def progress(step, loss, p=progress_start, mode=mode, fold=fold):
                stage.update(p + step, 16 * STEPS, f"{year} {mode} fold {fold + 1}, loss {loss:.3f}")

            path = OUT / f"{year}-{mode}-{fold}.pt"
            if not path.is_file():
                samples = Batch(waves, labels, train, g.size, mode == "mixed")
                model = fit(samples, 3620 + 4 * (year == 2022) + fold, progress)
                temp = path.with_suffix(".partial")
                torch.save(model.state_dict(), temp)
                temp.replace(path)
            model = reload_model(path, g.size)
            top[test] = predict(model, [waves[k] for k in test])
            if len(group_test):
                pair[group_test] = predict(model, [overlaps[k] for k in group_test])
            stage.update(progress_start + STEPS, 16 * STEPS)
            print("Finished", year, mode, fold, flush=True)
        assert np.isfinite(pair).all() and np.all(pair[gf >= 0].sum(1) > 0)
        results[mode] = pair[gf >= 0]
        results[mode + "_single"] = top[sf >= 0]
        results["covered"] = covered[gf >= 0]
    np.savez_compressed(OUT / f"pred-{year}.npz", **results)


def main():
    torch.set_num_threads(3)
    _, groups = load()
    solo, group = tables()
    waves, overlaps = [restore(OUT / (k + ".npz")) for k in ("single", "group")]
    run = Run("0362 Train on mixtures of individual calls", ["networks"])
    with run.stage("networks") as stage:
        for i, year in enumerate((2020, 2022)):
            fit_year(groups[year], year, solo, group, waves, overlaps, stage, i * 8)


if __name__ == "__main__":
    main()
