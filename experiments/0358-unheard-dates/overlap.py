"""Apply frozen identification models without reading the reference answers."""

from held import OUT, archive, save  # isort: skip

import numpy as np
import torch
from crowgpt.progress import Run
from mixtures import predict
from rooks import load
from train import MODES, reload_model
from wavebank import OUT as MODELS
from wavebank import restore


def fixed(waves, names, year, mode, folder=MODELS):
    votes = []
    for fold in range(4):
        net = reload_model(folder / f"{year}-{mode}-{fold}.pt", names)
        votes.append(predict(net, waves))
    return np.mean(votes, axis=0)


def main():
    torch.set_num_threads(3)
    data = archive(OUT / "group-features.npz")
    assert "names" not in data
    waves = restore(OUT / "group-waves.npz")
    _, groups = load()
    assert len(waves) == len(data["start"])
    run = Run("0358 Two voices on unheard dates", ["inference"])
    with run.stage("inference") as stage:
        for order, year in enumerate((2020, 2022)):
            use = np.flatnonzero(data["year"] == year)
            clips = [waves[k] for k in use]
            scores = {}
            for j, model in enumerate(MODES):
                scores[model] = fixed(clips, groups[year].size, year, model)
                stage.update(order * len(MODES) + j + 1, 2 * len(MODES))
            scores.update({k: data[k][use] for k in ("stem", "start", "end")})
            save(OUT / f"pred-{year}.npz", scores)


if __name__ == "__main__":
    main()
