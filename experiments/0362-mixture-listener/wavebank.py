"""Band-limit raw voices from the fixed individual and joint event tables."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="3", MKL_NUM_THREADS="3"
)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "0340-social-timing"), str(ROOT / "crowgpt" / "src")]
sys.path[:0] = [str(HERE.parent / p) for p in ("0343-voice-check", "0356-continuous-rooks")]

import hashlib
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import soundfile as sf
from crowgpt.progress import Run
from rooks import DATA, SECOND, SOURCE
from scipy.signal import butter, resample_poly, sosfiltfilt
from stream import SR as RAW_SR

OUT = DATA / "experiments" / HERE.name
GROUP = OUT.parent / "0361-two-voices"
SINGLE = OUT.parent / "0343-voice-check"
SR = 24000
BAND = butter(4, [300, 10300], btype="bandpass", fs=RAW_SR, output="sos")


def prepare(x):
    v = resample_poly(sosfiltfilt(BAND, x), 1, 2).astype("f")
    fade = np.linspace(0, 1, min(120, len(v) // 5), dtype="f")
    v[: len(fade)] *= fade
    v[-len(fade) :] *= fade[::-1]
    return v / np.sqrt(np.mean(v * v) + 1e-14)


def from_tape(tape, a, b, mic, digest=None):
    left = round(int(a) * RAW_SR / SECOND)
    n = round(int(b) * RAW_SR / SECOND) - left
    tape.seek(left)
    y = tape.read(n, always_2d=True, dtype="float32")
    assert len(y) == n
    if mic is None:
        db = (sosfiltfilt(BAND, y, axis=0) ** 2).mean(0)
        mic = int(db.argmax())
    v = y[:, mic].copy()
    if digest is not None and hashlib.sha256(v.tobytes()).hexdigest() != digest:
        raise ValueError("Channel or waveform changed")
    return prepare(v)


def work(path, items):
    with sf.SoundFile(path) as tape:
        assert tape.samplerate == RAW_SR
        return [(i, from_tape(tape, a, b, mic, digest)) for i, a, b, mic, digest in items]


def pieces(raw, data):
    for stem in np.unique(data["stem"]):
        rows = [
            (
                i,
                data["start"][i],
                data["end"][i],
                data["mic"][i],
                data["sha"][i] if "sha" in data else None,
            )
            for i in np.flatnonzero(data["stem"] == stem)
        ]
        for start in range(0, len(rows), 60):
            yield raw / (stem + ".flac"), rows[start : start + 60]


def store(path, sounds):
    data = np.concatenate(sounds)
    assert np.isfinite(data).all()
    tmp = path.with_suffix(".part.npz")
    np.savez(tmp, offsets=np.cumsum([0, *map(len, sounds)]), wave=data)
    tmp.replace(path)


def restore(path):
    with np.load(path, allow_pickle=False) as z:
        values, offsets = z["wave"], z["offsets"]
    assert offsets[0] == 0 and offsets[-1] == len(values) and np.all(np.diff(offsets) > 0)
    return np.split(values, offsets[1:-1])


def audio(path, data, raw, stage):
    n = len(data["start"])
    if not path.exists():
        waves = [None] * n
        done = 0
        with ProcessPoolExecutor(3) as pool:
            pending = [pool.submit(work, *task) for task in pieces(raw, data)]
            for future in as_completed(pending):
                result = future.result()
                for i, v in result:
                    waves[i] = v
                done += len(result)
                stage.update(done, n)
        store(path, waves)
    assert len(restore(path)) == n
    stage.update(n, n)


def tables():
    body = []
    for f in (SINGLE / "voices.npz", GROUP / "features.npz"):
        with np.load(f, allow_pickle=False) as z:
            body.append(
                {
                    k: z[k]
                    for k in ("stem", "start", "end", "mic", "sha", "name", "names", "margin")
                    if k in z
                }
            )
    return body


def main():
    OUT.mkdir(exist_ok=True)
    run = Run("0362 Individual voice bank and natural overlaps", ["single", "group"])
    for key, data in zip(("single", "group"), tables()):
        with run.stage(key) as stage:
            audio(OUT / (key + ".npz"), data, SOURCE / "audio", stage)


if __name__ == "__main__":
    main()
