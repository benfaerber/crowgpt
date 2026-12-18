"""Apply both frozen neural networks to every 0356 detection."""

from candidates import dest, read_single  # isort: skip

import numpy as np
import torch
from crowgpt.progress import Run
from held import save
from pair_names import clips, guess
from twotimes import YEARS, args, splits


def main():
    batch = args()
    out = dest(batch)
    out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(3)
    tables = {}
    run = Run("0374 Score single detections with two networks " + out.name, ["read", "predict"])
    with run.stage("read") as stage:
        count = 0
        for y in YEARS:
            data = read_single(batch, y)
            audio = {}
            for s in batch.stems:
                if not s.startswith(str(y)):
                    continue
                ids = np.flatnonzero(data["stem"] == s)
                spans = np.column_stack([data["start"][ids], data["end"][ids], np.ones(len(ids))])
                for j, (wave, _, _) in zip(ids, clips(batch.audio / (s + ".flac"), spans), strict=True):
                    audio[j] = wave
                count += 1
                stage.update(count, len(batch.stems))
            tables[y] = data, [audio[i] for i in range(len(data["stem"]))]
    with run.stage("predict") as stage:
        for i, y in enumerate(YEARS):
            data, waves = tables[y]
            assignment = [np.flatnonzero(np.isin(data["stem"], test)) for _, _, test in splits(batch)]
            predictions = {k: data[k] for k in ("stem", "start", "end")}
            for j, mode in enumerate(("mixed", "alone")):
                predictions[mode] = guess(waves, assignment, y, data["voice"].shape[1], mode, batch.dev)
                stage.update(i * 2 + j + 1, 4)
            save(out / f"scores-{y}.npz", predictions)
            print(y, len(waves), "unmarked")


if __name__ == "__main__":
    main()
