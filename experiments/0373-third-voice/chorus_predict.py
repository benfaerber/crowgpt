"""Extract whole natural groups, then run the existing single and paired models."""

from larger import collection, settings, qualified  # isort: skip

import numpy as np
import torch
from crowgpt.progress import Run
from held import archive, save
from pair_names import clips, guess
from rooks import load
from train import MODES
from twotimes import YEARS, splits
from wavebank import OUT as MODELS
from wavebank import store


def audio(batch, table):
    result = {}
    for s in sorted(set(table["stem"])):
        ids = np.flatnonzero(table["stem"] == s)
        spans = np.column_stack([table["start"][ids], table["end"][ids], np.ones(len(ids))])
        for j, (v, _, _) in zip(ids, clips(batch.audio / (s + ".flac"), spans), strict=True):
            result[j] = v
    return [result[k] for k in range(len(table["stem"]))]


def validate(batch, y, data, truth):
    keep = (truth["names"].sum(1) == 2) & qualified(truth)
    old = archive((MODELS if batch.dev else batch.previous) / f"pred-{y}.npz")
    if batch.dev:
        ref = archive(MODELS.parent / "0361-two-voices" / "features.npz")
        rows = np.char.startswith(ref["stem"], str(y))
        for k in ("stem", "start", "end"):
            np.testing.assert_array_equal(data[k][keep], ref[k][rows])
    else:
        for k in ("stem", "start", "end"):
            np.testing.assert_array_equal(data[k][keep], old[k])
    for key in MODES:
        # Calls share the fixed network, but floating point arithmetic can differ with batch size.
        np.testing.assert_allclose(data[key][keep], old[key], rtol=1e-4, atol=5e-6)
    return int(keep.sum())


def main():
    batch = settings()
    batch.dest.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(3)
    files, groups = load()
    lengths = batch.lengths()
    run = Run("0373 Frozen listeners on " + batch.dest.name + " groups", ["audio", "predict", "check"])
    sets = {}
    with run.stage("audio") as stage:
        for i, y in enumerate(YEARS):
            data = collection(files, groups, y, batch, lengths)
            save(batch.dest / f"reference-{y}.npz", data)
            v = audio(batch, data)
            store(batch.dest / f"waves-{y}.npz", v)
            sets[y] = v
            stage.update(i + 1, len(YEARS))
    with run.stage("predict") as stage:
        for i, y in enumerate(YEARS):
            data = archive(batch.dest / f"reference-{y}.npz")
            pred = {k: data[k] for k in ("stem", "start", "end")}
            routing = [np.flatnonzero(np.isin(pred["stem"], test)) for _, _, test in splits(batch)]
            for j, model in enumerate(MODES):
                pred[model] = guess(sets[y], routing, y, groups[y].size, model, batch.dev)
                stage.update(2 * i + j + 1, 4)
            save(batch.dest / f"frozen-{y}.npz", pred)
    with run.stage("check") as stage:
        for i, y in enumerate(YEARS):
            n = validate(
                batch,
                y,
                archive(batch.dest / f"frozen-{y}.npz"),
                archive(batch.dest / f"reference-{y}.npz"),
            )
            print(y, len(sets[y]), "complete groups", n, "earlier pairs reproduced")
            stage.update(i + 1, len(YEARS))


if __name__ == "__main__":
    main()
