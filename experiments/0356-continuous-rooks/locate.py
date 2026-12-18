"""Fit and freeze full-recording call proposals ahead of evaluation."""

from stream import OUT, SECOND, SOURCE, SR, roster  # isort: skip

import numpy as np
import soundfile as sf
from crowgpt.progress import Run
from detector import proposals, train_folds
from rooks import load


def locate(stems):
    for s in stems:
        p = np.load(OUT / "posteriors" / (s + ".npy"), allow_pickle=False)
        samples = sf.info(SOURCE / "audio" / (s + ".flac")).frames
        length = round(samples * SECOND / SR)
        spans = proposals(p, length)
        np.save(OUT / "proposals" / (s + ".npy"), spans)


def main():
    for folder in ("models", "posteriors", "proposals"):
        (OUT / folder).mkdir(exist_ok=True)
    stems = roster()
    files, _ = load()
    labels = {k: files[int(k[:4])][k] for k in stems}
    run = Run("0356 Learn call boundaries on separate dates", ["fit", "decode"])
    with run.stage("fit") as stage:
        train_folds(labels, stems, stage)
    with run.stage("decode") as stage:
        locate(stems)
        stage.update(1, 1)


if __name__ == "__main__":
    main()
