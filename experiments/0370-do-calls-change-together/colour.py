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
    str(HERE.parent / k)
    for k in ("0364-across-the-array", "0343-voice-check", "0356-continuous-rooks", "0358-unheard-dates")
]

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import soundfile as sf
from arrival import OUT as SPATIAL
from crowgpt.progress import Run
from extract import NFFT, SR, clip, eligible, levels
from held import RAW, archive, held, save
from rooks import DATA, SECOND, SOURCE, load
from scipy.fft import rfft
from scipy.ndimage import gaussian_filter1d
from stream import roster

OUT = DATA / "experiments" / HERE.name
F = np.fft.rfftfreq(NFFT, 1 / SR)
KEEP = (F >= 500) & (F <= 6000)
SIZE = int(KEEP.sum())
WINDOW = np.hanning(NFFT)
TRIM = SR // 50
HOP = SR // 200


def split(v):
    v = v[TRIM:-TRIM].astype(float)
    frames = np.lib.stride_tricks.sliding_window_view(v, NFFT)[::HOP]
    z = rfft(frames * WINDOW, axis=1)[:, KEEP]
    p = np.mean(np.abs(z) ** 2, axis=0)
    db = 10 * np.log10(p + 1e-20)
    db = np.maximum(db - db.max(), -45)
    smooth = gaussian_filter1d(db, 5.0)
    residual = db - smooth
    return residual / max(np.linalg.norm(residual), 1e-8), smooth


def observe(tape, a, b, quiet):
    raw = clip(tape, a, b)[:, :4]
    level = levels(raw)
    mic = int(level.argmax())
    fine, broad = split(raw[:, mic])
    background = np.zeros(SIZE)
    if quiet >= 0:
        background = split(clip(tape, quiet, quiet + 160000)[:, mic])[0]
    return {"fine": fine, "envelope": broad, "db": level[mic], "mic": mic, "background": background}


def read(path, rows):
    with sf.SoundFile(path) as tape:
        assert tape.samplerate == SR
        return [observe(tape, *t) for t in rows]


def inputs(more):
    return ("additional", held(), RAW) if more else ("original", roster(), SOURCE / "audio")


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--additional", action="store_true")
    return inputs(p.parse_args().additional)


def cache(path):
    return archive(OUT / (path + ".npz"))


def main():
    key, stems, folder = args()
    existing = archive(SPATIAL / (key + ".npz"))
    files, _ = load()
    tasks = []
    quiet = []
    q = 0
    for s in sorted(stems):
        path = folder / (s + ".flac")
        length = round(sf.info(path).duration * SECOND)
        events = files[int(s[:4])][s]
        rows = []
        for k, margin, start in eligible(events, length):
            m = events[k]
            assert (s, k, margin, m.name, m.start, m.end) == tuple(
                existing[name][q] for name in ("stem", "row", "margin", "name", "start", "end")
            )
            rows.append((m.start, m.end, start))
            quiet.append(start)
            q += 1
        tasks.extend((path, rows[i : i + 64]) for i in range(0, len(rows), 64))
    assert q == len(existing["row"])
    out = {}
    with Run("0370 Spectra on " + key + " dates", ["sound"]).stage("sound") as stage:
        done = 0
        with ProcessPoolExecutor(4) as pool:
            work = {pool.submit(read, *v): i for i, v in enumerate(tasks)}
            for future in as_completed(work):
                out[work[future]] = future.result()
                done += len(out[work[future]])
                stage.update(done, q)
    sound = [v for i in range(len(tasks)) for v in out[i]]
    file = {k: np.stack([r[k] for r in sound]) for k in sound[0]}
    file.update(existing)
    file["quiet"] = np.array(quiet)
    file["duration"] = file["end"] - file["start"]
    if key == "original":
        dev = archive(OUT.parent / "0343-voice-check" / "voices.npz")
        np.testing.assert_array_equal(dev["mic"], file["mic"])
        np.testing.assert_allclose(dev["db"][np.arange(q), file["mic"]], file["db"], atol=1e-4)
    OUT.mkdir(exist_ok=True, parents=True)
    save(OUT / (key + ".npz"), file)
    print(len(file["duration"]), "calls and", np.sum(file["quiet"] >= 0), "quiet controls")


if __name__ == "__main__":
    main()
