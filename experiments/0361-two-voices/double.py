"""Read eligible two-name annotations and compute features of each entire group."""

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

sys.path[:0] = [
    str(HERE.parent / k) for k in ("0343-voice-check", "0356-continuous-rooks", "0360-overlapping-birds")
]

from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass

import numpy as np
import soundfile as sf
from choruses import participants
from crowgpt.progress import Run
from extract import Ear, clip, levels, pad, spectral, unmarked
from rooks import DATA, SECOND, SOURCE, load
from stream import roster

OUT = DATA / "experiments" / HERE.name
ENCODER = None


@dataclass
class Label:
    stem: str
    start: int
    end: int
    margin: int
    quiet: int
    names: tuple


def selected(stem, marks, g, length):
    prior = 0
    legal = unmarked(marks, length)
    for j, m in enumerate(marks):
        tail = marks[j + 1].start if j + 1 < len(marks) else length
        margin = min(m.start - prior, tail - m.end)
        prior = max(prior, m.end)
        pair = participants(g, m)
        if len(pair) != 2 or margin < 50000 or not 160000 <= m.end - m.start <= 2000000:
            continue
        quiet = -1
        if len(legal):
            starts = np.clip(m.start, legal[:, 0], legal[:, 1])
            near = int(starts[np.argmin(abs(m.start - starts))])
            if abs(near - m.start) <= 15 * SECOND:
                quiet = near
        yield Label(stem, m.start, m.end, margin, quiet, pair)


def init():
    global ENCODER
    ENCODER = Ear()


def sections(y):
    stop = 14400
    return [y, y[:stop], y[-stop:]]


def describe(tape, m):
    wave = clip(tape, m.start, m.end)
    db = levels(wave)
    best = db.argmax()
    c = wave.shape[1]
    empty = clip(tape, m.quiet, m.quiet + 160000)[:, best] if m.quiet >= 0 else np.zeros(7680, "f")
    iq = ENCODER.embed(empty)
    zq = spectral(empty)
    ear = np.zeros((4, 3, len(iq)), dtype="f")
    bands = np.zeros((4, 3, len(zq)))
    for k in range(c):
        for j, s in enumerate(sections(wave[:, k])):
            if j and len(s) == len(wave):
                ear[k, j] = ear[k, 0]
                bands[k, j] = bands[k, 0]
            else:
                ear[k, j] = ENCODER.embed(s)
                bands[k, j] = spectral(s)
    return {
        **vars(m),
        "ear": ear[best, 0],
        "spectrum": bands[best, 0],
        "channels": c,
        "multi_ear": ear,
        "multi_spectrum": bands,
        "mic": best,
        "mic_level": np.r_[pad(db), np.eye(4)[best], c],
        "background_ear": iq,
        "background_spectrum": zq,
    }


def part_job(rows):
    with sf.SoundFile(SOURCE / "audio" / (rows[0].stem + ".flac")) as tape:
        return [describe(tape, m) for m in rows]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files, g = load()
    jobs = []
    for s in roster():
        y = int(s[:4])
        length = round(sf.info(SOURCE / "audio" / (s + ".flac")).duration * SECOND)
        labels = list(selected(s, files[y][s], g[y], length))
        jobs.extend(labels[i : i + 8] for i in range(0, len(labels), 8))
    total = sum(map(len, jobs))
    assert total == 383
    run = Run("0361 Overlap voice measurements", ["measure"])
    with run.stage("measure") as stage, ProcessPoolExecutor(4, initializer=init) as pool:
        pending = {pool.submit(part_job, t): k for k, t in enumerate(jobs)}
        parts = {}
        done = 0
        for f in as_completed(pending):
            rows = f.result()
            parts[pending[f]] = rows
            done += len(rows)
            stage.update(done, total)
        rows = [r for i in range(len(jobs)) for r in parts[i]]
        data = {k: np.stack([v[k] for v in rows]) for k in rows[0]}
        data["date"] = np.array([s[:8] for s in data["stem"]])
        duration = np.log((data["end"] - data["start"]) / SECOND)
        data["length"] = np.column_stack([duration**i for i in (1, 2, 3)])
        assert all(np.isfinite(t).all() for t in data.values() if t.dtype.kind == "f")
        np.savez_compressed(OUT / "features.npz", **data)


if __name__ == "__main__":
    main()
