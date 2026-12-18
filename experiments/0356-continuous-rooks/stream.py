"""Unlabelled acoustic front end. One row every 20 ms through entire recordings."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="3", MKL_NUM_THREADS="3"
)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "0340-social-timing"), str(ROOT / "crowgpt" / "src")]

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import soundfile as sf
from crowgpt.progress import Run
from rooks import DATA, SECOND, SOURCE
from scipy.fft import rfft
from scipy.ndimage import uniform_filter1d

OUT = DATA / "experiments" / HERE.name
FILES_SHA = "d372e0d14244df9e1ac76fad7558a9847a5446c4bc8ddaaf18884bb5d4fafd8f"
SR = 48000
STEP = 20000
HOP = SR * STEP // SECOND
FFT = 1536
WINDOW = np.hanning(FFT).astype("f")
POWER = float(WINDOW.sum() ** 2)
FREQ = np.fft.rfftfreq(FFT, 1 / SR)
EDGES = np.geomspace(220, 11200, 98)
USE = (FREQ > EDGES[0]) & (FREQ < EDGES[-1])
WIDTH = np.maximum(np.minimum(np.diff(EDGES)[:-1], np.diff(EDGES)[1:]), SR / FFT)
BANDS = np.maximum(0, 1 - np.abs(FREQ[USE, None] - EDGES[1:-1]) / WIDTH).astype("f")
BANDS /= BANDS.sum(0)


def roster():
    """Derive the same frozen list from the local audio if the manifest is missing."""
    m = OUT / "files.json"
    body = (
        m.read_bytes()
        if m.exists()
        else (
            json.dumps(
                sorted(
                    p.stem for p in (SOURCE / "audio").glob("*.flac") if p.stem[:4] in {"2020", "2022"}
                ),
                indent=2,
            )
            + "\n"
        ).encode()
    )
    if hashlib.sha256(body).hexdigest() != FILES_SHA:
        raise ValueError("Restore the original 24 recordings or the frozen manifest")
    return json.loads(body)


def folds(stems):
    by_day = {}
    for year in sorted({s[:4] for s in stems}):
        for i, d in enumerate(sorted({s[:8] for s in stems if s[:4] == year})):
            by_day[d] = i % 4
    return {s: by_day[s[:8]] for s in stems}


def band_levels(samples, channels):
    """Select one channel per frame using smoothed high-frequency energy."""
    wave = samples.reshape(-1, HOP, channels)
    energy = np.mean(np.diff(wave, axis=1) ** 2, axis=1)
    mic = np.argmax(uniform_filter1d(energy, 7, axis=0, mode="nearest"), axis=1)
    pad = (FFT - HOP) // 2
    x = np.pad(samples, ((pad, pad), (0, 0)))
    frames = np.lib.stride_tricks.sliding_window_view(x, FFT, axis=0)[::HOP]
    chosen = frames[np.arange(len(wave)), mic]
    spec = rfft(chosen * WINDOW, axis=1)[:, USE]
    power = (spec.real**2 + spec.imag**2) @ BANDS / POWER
    return 10 * np.log10(power + 1e-14)


def levels_file(path):
    with sf.SoundFile(path) as tape:
        if tape.samplerate != SR or tape.channels not in (2, 4, 6):
            raise ValueError((path, tape.samplerate, tape.channels))
        total = (len(tape) + HOP - 1) // HOP
        rows = []
        for start in range(0, total, 2048):
            end = min(start + 2048, total)
            # Four extra hops each way for channel smoothing and FFT context.
            a, b = start - 4, end + 4
            tape.seek(max(0, a * HOP))
            y = tape.read(b * HOP - tape.tell(), dtype="float32", always_2d=True)
            left = max(0, -a * HOP)
            right = (b - a) * HOP - left - len(y)
            x = np.pad(y, ((left, right), (0, 0)))
            rows.append(band_levels(x, tape.channels)[4:-4])
    values = np.vstack(rows)
    assert len(values) == total and np.isfinite(values).all()
    return np.rint(values * 4).astype(np.int16)


def acoustic(levels):
    """Same transform in training and at test. Uses only the recording's waveform."""
    db = levels.astype("f") / 4
    floor = np.quantile(db[::5], 0.2, axis=0).astype("f")
    above = np.clip((db - floor) / 15, -1.5, 4)
    relative = np.clip((db - db.max(1, keepdims=True)) / 25, -2, 0)
    return np.ascontiguousarray(np.column_stack([above, relative]), dtype="f")


def read(stem):
    return acoustic(np.load(OUT / "levels" / (stem + ".npy"), allow_pickle=False))


def measure(stem):
    out = OUT / "levels" / (stem + ".npy")
    if not out.is_file():
        levels = levels_file(SOURCE / "audio" / (stem + ".flac"))
        tmp = out.with_suffix(".part.npy")
        np.save(tmp, levels)
        tmp.replace(out)
    return stem, len(np.load(out, mmap_mode="r", allow_pickle=False))


def main():
    stems = roster()
    (OUT / "levels").mkdir(parents=True, exist_ok=True)
    run = Run("0356 Full recording spectra", ["features"])
    with run.stage("features") as stage, ProcessPoolExecutor(3) as pool:
        futures = [pool.submit(measure, s) for s in stems]
        count = 0
        for i, future in enumerate(as_completed(futures), 1):
            s, n = future.result()
            count += n
            stage.update(i, len(stems))
            print(i, s, n, flush=True)
    print(count, "frames", round(count * STEP / SECOND / 3600, 2), "hours")


if __name__ == "__main__":
    main()
