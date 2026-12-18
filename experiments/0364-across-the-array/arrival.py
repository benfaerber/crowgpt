"""Timing measurements within microphones in pairs, independent of caller names."""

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
    str(HERE.parent / k) for k in ("0343-voice-check", "0356-continuous-rooks", "0358-unheard-dates")
]

from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import soundfile as sf
from crowgpt.progress import Run
from extract import SR, clip, delay, eligible
from held import RAW, held
from rooks import DATA, SECOND, SOURCE, load
from stream import roster
from voice import read

OUT = DATA / "experiments" / HERE.name
WIDTH = 5 * SECOND


def split_peaks(wave):
    """Whole call and both disjoint halves. One delay and peak per stereo pair."""
    n = len(wave) // 2
    if n < 1900 or wave.shape[1] not in (2, 4, 6):
        raise ValueError("Need a separate stereo sample in each half")
    z = np.zeros((3, 3, 2))
    for j, x in enumerate((wave, wave[:n], wave[n:])):
        z[j, : wave.shape[1] // 2] = delay(x).reshape(-1, 2)
    return z


def chunk(path, rows):
    with sf.SoundFile(path) as tape:
        if tape.samplerate != SR:
            raise ValueError("Sample rate mismatch")
        return np.stack([split_peaks(clip(tape, a, b)) for a, b in rows])


def extract(folder, stems, files, stage):
    items = []
    jobs = []
    for stem in sorted(stems):
        path = folder / (stem + ".flac")
        marks = files[int(stem[:4])][stem]
        length = round(sf.info(path).duration * SECOND)
        last = max(m.end for m in marks)
        pairs = []
        for j, margin, _ in eligible(marks, length):
            m = marks[j]
            items.append(
                {
                    "stem": stem,
                    "start": m.start,
                    "end": m.end,
                    "row": j,
                    "margin": margin,
                    "name": m.name,
                    "complete": (m.start // WIDTH + 1) * WIDTH <= last,
                }
            )
            pairs.append((m.start, m.end))
        jobs.extend((path, pairs[k : k + 64]) for k in range(0, len(pairs), 64))
    data = {k: np.array([q[k] for q in items]) for k in items[0]}
    with ProcessPoolExecutor(4) as pool:
        tasks = {pool.submit(chunk, *r): k for k, r in enumerate(jobs)}
        parts = {}
        done = 0
        for f in as_completed(tasks):
            parts[tasks[f]] = f.result()
            done += len(parts[tasks[f]])
            stage.update(done, len(items))
    data["peaks"] = np.concatenate([parts[j] for j in range(len(jobs))])
    assert len(data["peaks"]) == len(items) and np.isfinite(data["peaks"]).all()
    return data


def main(fresh):
    name = "additional" if fresh else "original"
    OUT.mkdir(exist_ok=True)
    files, _ = load()
    run = Run("0364 Arrival delay on " + name + " dates", ["audio"])
    with run.stage("audio") as stage:
        data = extract(RAW if fresh else SOURCE / "audio", held() if fresh else roster(), files, stage)
        if not fresh:
            original = read()
            for key in ("stem", "start", "end", "row", "margin", "name"):
                np.testing.assert_array_equal(data[key], original[key])
            np.testing.assert_allclose(data["peaks"][:, 0, :2].reshape(-1, 4), original["gcc"])
        np.savez_compressed(OUT / (name + ".npz"), **data)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--additional", action="store_true")
    main(parser.parse_args().additional)
