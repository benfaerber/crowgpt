"""Measure each detector interval on the raw microphones, without reference marks."""

import hashlib
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

from stream import HERE, OUT, SECOND, SOURCE, roster  # isort: skip

sys.path.insert(0, str(HERE.parent / "0343-voice-check"))
os.environ.update(OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
import numpy as np
import soundfile as sf
from crowgpt.progress import Run
from extract import Ear, clip, delay, levels, pad, spectral

ENCODER = None


def init():
    global ENCODER
    ENCODER = Ear()


def measure(tape, stem, left, right, confidence):
    x = clip(tape, int(left), int(right))
    db = levels(x)
    mic = int(np.argmax(db))
    y = x[:, mic].copy()
    return {
        "stem": stem,
        "start": int(left),
        "end": int(right),
        "confidence": float(confidence),
        "channels": x.shape[1],
        "mic": mic,
        "db": pad(db),
        "gcc": pad(delay(x)),
        "spectrum": spectral(y),
        "ear": ENCODER.embed(y),
    }


def tasks(out, stems):
    for s in stems:
        path = out / "proposals" / (s + ".npy")
        intervals = np.load(path, allow_pickle=False)
        key = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        for i in range(0, len(intervals), 64):
            yield out / "parts" / f"{s}_{key}_{i}.npz", s, intervals[i : i + 64]


def worker(task):
    result, stem, intervals, fname = task
    if not result.exists():
        with sf.SoundFile(fname) as tape:
            rows = [measure(tape, stem, *r) for r in intervals]
        body = {key: np.stack([r[key] for r in rows]) for key in rows[0]}
        tmp = result.with_suffix(".part.npz")
        np.savez_compressed(tmp, **body)
        tmp.replace(result)
    return len(intervals)


def extract_all(out, stems, raw, title):
    run = Run(title, ["clips", "assemble"])
    (out / "parts").mkdir(exist_ok=True)
    jobs = [(*t, raw / (t[1] + ".flac")) for t in tasks(out, stems)]
    total = sum(len(t[2]) for t in jobs)
    with run.stage("clips") as stage, ProcessPoolExecutor(4, initializer=init) as pool:
        futures = [pool.submit(worker, t) for t in jobs]
        done = 0
        for f in as_completed(futures):
            done += f.result()
            stage.update(done, total)
    with run.stage("assemble") as stage:
        parts = []
        for path, s, spans, _ in jobs:
            with np.load(path, allow_pickle=False) as z:
                assert np.all(z["stem"] == s)
                np.testing.assert_array_equal(z["start"], spans[:, 0])
                np.testing.assert_array_equal(z["end"], spans[:, 1])
                parts.append(dict(z))
        result = {key: np.concatenate([a[key] for a in parts]) for key in parts[0]}
        assert all(np.isfinite(x).all() for x in result.values() if x.dtype.kind == "f")
        np.savez_compressed(out / "detections.npz", **result)
        stage.update(done, total)


def detected(out):
    with np.load(out / "detections.npz", allow_pickle=False) as z:
        data = dict(z)
    data["date"] = np.array([s[:8] for s in data["stem"]])
    data["year"] = np.array([int(s[:4]) for s in data["stem"]])
    data["mic_level"] = np.column_stack((data["db"], np.eye(4)[data["mic"]], data["channels"]))
    length = np.log((data["end"] - data["start"]) / SECOND)
    data["length"] = np.column_stack([length**i for i in (1, 2, 3)])
    return data


if __name__ == "__main__":
    extract_all(OUT, roster(), SOURCE / "audio", "0356 Measure automatically detected audio")
