"""Extract only the labeled call and a nearby stretch without any label."""

import hashlib
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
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
sys.path.append(str(HERE.parent / "0328-outside-evidence"))

import numpy as np
import soundfile as sf
from crowgpt.progress import Run
from rooks import DATA, SECOND, SOURCE, load
from scipy.signal import butter, sosfiltfilt
from sounds import Ear

OUT = DATA / "experiments" / HERE.name
SR = 48000
NFFT = 1536
BAND = butter(4, [300, 10000], btype="bandpass", output="sos", fs=SR)
FREQ = np.fft.rfftfreq(NFFT, 1 / SR)
EDGES = np.geomspace(300, 11000, 97)
USE = (FREQ >= EDGES[0]) & (FREQ < EDGES[-1])
CENTERS = np.sqrt(EDGES[1:] * EDGES[:-1])
WIDTH = np.maximum(np.diff(EDGES), SR / NFFT)
FILTER = np.maximum(1 - np.abs(FREQ[USE, None] - CENTERS) / WIDTH, 0)
FILTER /= FILTER.sum(0)
EAR = None


def spectral(clip):
    """96 log-frequency bins, mean, deviation and thirds. Relative level only."""
    frames = np.lib.stride_tricks.sliding_window_view(clip, NFFT)[::240]
    spec = np.abs(np.fft.rfft(frames * np.hanning(NFFT), axis=1)[:, USE]) ** 2
    bands = spec @ FILTER
    log = np.clip(10 * np.log10((bands + 1e-12) / (bands.max() + 1e-12)), -50, 0)
    return np.concatenate([log.mean(0), log.std(0), *(part.mean(0) for part in np.array_split(log, 3))])


def unmarked(marks, length):
    """Legal starts of a 160 ms clip 300 ms or more from any annotation."""
    end = 0
    bounds = []
    for m in [*marks, None]:
        right = (m.start if m is not None else length) - 460000
        if right >= end + 300000:
            bounds.append((end + 300000, right))
        if m is not None:
            end = max(end, m.end)
    return np.array(bounds, dtype=np.int64)


def eligible(events, length):
    end = 0
    bounds = unmarked(events, length)
    for j, m in enumerate(events):
        following = events[j + 1].start if j + 1 < len(events) else length
        margin = min(m.start - end, following - m.end)
        end = max(end, m.end)
        if not m.call or margin < 50000 or not 80000 <= m.end - m.start <= 2000000:
            continue
        quiet = -1
        if len(bounds):
            candidates = np.clip(m.start, bounds[:, 0], bounds[:, 1])
            candidate = int(candidates[np.argmin(abs(candidates - m.start))])
            if abs(candidate - m.start) <= 15 * SECOND:
                quiet = candidate
        yield j, margin, quiet


def jobs():
    files, _ = load()
    tasks = []
    for year in (2020, 2022):
        for stem, events in files[year].items():
            path = SOURCE / "audio" / (stem + ".flac")
            if not path.is_file():
                continue
            info = sf.info(path)
            assert info.samplerate == SR and info.channels in (2, 4)
            selected = [
                (i, events[i], margin, q)
                for i, margin, q in eligible(events, round(SECOND * info.duration))
            ]
            for a in range(0, len(selected), 60):
                tasks.append((stem, selected[a : a + 60]))
    return tasks


def clip(tape, start, end):
    a, b = round(start * SR / SECOND), round(end * SR / SECOND)
    tape.seek(a)
    wave = tape.read(b - a, dtype="float32", always_2d=True)
    assert len(wave) == b - a
    return wave


def levels(raw):
    y = sosfiltfilt(BAND, raw, axis=0)
    return 10 * np.log10((y**2).mean(axis=0) + 1e-14)


def delay(raw):
    """Diagnostic only. Peak GCC-PHAT delay and peak magnitude in each recorder pair."""
    nfft = 1 << (len(raw) * 2 - 1).bit_length()
    spec = np.fft.rfft(raw * np.hanning(len(raw))[:, None], nfft, axis=0)
    freq = np.fft.rfftfreq(nfft, 1 / SR)
    cross = spec[:, ::2] * spec[:, 1::2].conj()
    mask = ((freq > 600) & (freq < 9000))[:, None]
    phat = mask * cross / (np.abs(cross) + 1e-6)
    corr = np.fft.irfft(phat, nfft, axis=0)
    lags = np.arange(-960, 961)
    window = corr[lags]
    return np.column_stack([lags[window.argmax(0)], window.max(0)]).ravel()


def pad(x):
    return np.pad(x, (0, 4 - len(x)))


def describe(tape, stem, item):
    j, m, margin, q = item
    wave = clip(tape, m.start, m.end)
    db = levels(wave)
    ch = int(np.argmax(db))
    y = wave[:, ch].copy()
    quiet = clip(tape, q, q + 160000) if q >= 0 else np.zeros((7680, wave.shape[1]), np.float32)
    noise = quiet[:, ch].copy()
    return {
        "stem": stem,
        "row": j,
        "start": m.start,
        "end": m.end,
        "name": m.name,
        "margin": margin,
        "quiet": q,
        "mic": ch,
        "channels": wave.shape[1],
        "db": pad(db),
        "floor": pad(levels(quiet)),
        "gcc": pad(delay(wave)),
        "sha": hashlib.sha256(y.tobytes()).hexdigest(),
        "spectrum": spectral(y),
        "background_spectrum": spectral(noise),
        "ear": EAR.embed(y),
        "background_ear": EAR.embed(noise),
    }


def init():
    global EAR
    EAR = Ear()


def part_path(stem, items):
    return OUT / "parts" / f"{stem}-{items[0][0]}.npz"


def extract(task):
    stem, items = task
    out = part_path(stem, items)
    if not out.exists():
        with sf.SoundFile(SOURCE / "audio" / (stem + ".flac")) as tape:
            rows = [describe(tape, stem, item) for item in items]
        body = {k: np.array([r[k] for r in rows]) for k in rows[0]}
        tmp = out.with_suffix(".partial.npz")
        np.savez_compressed(tmp, **body)
        tmp.replace(out)
    return len(items)


def main():
    (OUT / "parts").mkdir(parents=True, exist_ok=True)
    tasks = jobs()
    total = sum(len(items) for _, items in tasks)
    run = Run("0343 isolated rook voices", ["features", "assemble"])
    with run.stage("features") as stage, ProcessPoolExecutor(4, initializer=init) as pool:
        futures = [pool.submit(extract, t) for t in tasks]
        done = 0
        for future in as_completed(futures):
            done += future.result()
            stage.update(done, total)
    with run.stage("assemble") as stage:
        parts = []
        for t in tasks:
            with np.load(part_path(*t), allow_pickle=False) as z:
                assert list(z["row"]) == [j for j, *_ in t[1]]
                parts.append(dict(z))
        result = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
        assert all(np.isfinite(a).all() for a in result.values() if a.dtype.kind == "f")
        assert len(result["row"]) == total
        np.savez_compressed(OUT / "voices.npz", **result)
        stage.update(done, total)
    print(total, "calls,", len(set(result["sha"])), "unique waveforms")


if __name__ == "__main__":
    main()
