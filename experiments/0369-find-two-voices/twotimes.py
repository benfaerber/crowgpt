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

sys.path[:0] = [str(HERE.parent / "0358-unheard-dates"), str(HERE.parent / "0360-overlapping-birds")]

import argparse
from dataclasses import dataclass

import numpy as np
import soundfile as sf
from choruses import participants
from held import OUT as ADDITIONAL
from held import RAW, held
from rooks import DATA, SECOND, SOURCE
from stream import OUT as DEVELOPMENT
from stream import STEP, acoustic, folds, roster

OUT = DATA / "experiments" / HERE.name
YEARS = (2020, 2022)


def is_pair(g, m):
    return 160000 <= m.end - m.start <= 2 * SECOND and len(participants(g, m)) == 2


def target(g, marks, n):
    """0 none, 1 single, 2 pair, 3 multiple, 4 unknown, 5 song. Overlaps are groups."""
    y = np.zeros((n, 3), np.int32)
    skipped = np.zeros(n, bool)
    for m in marks:
        a, b = max(0, m.start // STEP), min(n, (m.end + STEP - 1) // STEP)
        if b <= a:
            continue
        if m.name == "Ignore":
            skipped[a:b] = True
            continue
        if is_pair(g, m):
            label = 2
            y[max(0, a - 2) : a + 2, 1] = 1
            y[max(0, b - 2) : b + 2, 2] = 1
        else:
            label = 1 if m.call else 5 if m.song else 3 if m.name == "Pls" else 4
        v = y[a:b, 0]
        # Keep target regions at shared frame edges.
        v[:] = np.where((v == 2) | (label == 2), 2, np.where(v > 0, 3, label))
    y[skipped, 0] = -100
    return y


@dataclass
class Collection:
    stems: list
    audio: Path
    previous: Path
    dest: Path
    dev: bool

    def lengths(self):
        return {s: round(sf.info(self.audio / (s + ".flac")).duration * SECOND) for s in self.stems}

    def frames(self, stem):
        if stem not in self.stems:
            raise KeyError(stem)
        return acoustic(np.load(self.previous / "levels" / (stem + ".npy"), allow_pickle=False))


def select(additional=False):
    if additional:
        return Collection(held(), RAW, ADDITIONAL, OUT / "additional", False)
    return Collection(roster(), SOURCE / "audio", DEVELOPMENT, OUT / "original", True)


def args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--additional", action="store_true")
    return select(parser.parse_args().additional)


def splits(batch):
    train = roster()
    partition = folds(train)
    for k in range(4):
        enrolled = [s for s in train if partition[s] != k]
        test = [s for s in batch.stems if not batch.dev or partition[s] == k]
        if {s[:8] for s in enrolled} & {s[:8] for s in test}:
            raise ValueError("Test date in training material")
        yield k, enrolled, test
