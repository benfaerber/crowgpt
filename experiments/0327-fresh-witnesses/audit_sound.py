"""Re-embed every cached call from raw audio under four treatments, for the audit.

full       untouched, to check the cache against the audio
narrow     500 to 2500 Hz only
air200/400 the treble that 200 or 400 m of extra air absorbs (ISO 9613, 10 C, 70 % humidity)
levelled   each recording's average call spectrum flattened to one shared shape

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python \
      experiments/0327-fresh-witnesses/audit_sound.py
"""

import contextlib
import io
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from scipy.ndimage import gaussian_filter1d  # noqa: E402

from audit import CACHE, DATA, REPO, Recordings  # noqa: E402

SR = 48000
OUT = CACHE / "audit-embeddings"
HZ = (0, 125, 250, 500, 1000, 2000, 4000, 8000, 24000)
DB_PER_KM = (0, 0.4, 1.0, 1.9, 3.7, 9.7, 32.8, 117, 1000)
TREATMENTS = ("full", "narrow", "air200", "air400", "levelled")


def source(row):
    if row["path"]:
        choices = [Path(row["path"]), DATA / row["path"].split("/data/", 1)[-1]]
    else:
        choices = [DATA / "species" / row["slug"] / "audio" / f"{row['ref']}.mp3",
                   *(CACHE / "crawl" / "audio" / "xeno_canto").glob(f"{row['ref']}.*")]
    return next(p for p in choices if p.is_file() and p.suffix != ".part")


class Treatment:
    """Changes one padded call in the frequency domain."""

    GRID = np.arange(100, 12001, 20.0)

    def __init__(self, cuts):
        spectra = [np.interp(self.GRID, np.fft.rfftfreq(len(c), 1 / SR),
                             np.abs(np.fft.rfft(c)) ** 2) for c in cuts]
        shape = 10 * np.log10(np.mean([s / s.sum() for s in spectra], axis=0) + 1e-9)
        smooth = gaussian_filter1d(shape, 300 / 20, mode="nearest")
        target = -6 * np.log2(np.maximum(self.GRID, 1000) / 1000)
        gain = target - smooth
        self.gain = np.clip(gain - np.median(gain[(self.GRID > 800) & (self.GRID < 2000)]), -25, 25)

    def decibels(self, name, hz):
        if name == "narrow":
            return np.where((hz >= 500) & (hz <= 2500), 0.0, -80.0)
        if name.startswith("air"):
            return -np.interp(hz, HZ, DB_PER_KM) * int(name[3:]) / 1000
        if name == "levelled":
            return np.interp(hz, self.GRID, self.gain)
        return np.zeros_like(hz)

    def __call__(self, name, cut):
        if name == "full":
            return cut
        hz = np.fft.rfftfreq(len(cut), 1 / SR)
        return np.fft.irfft(np.fft.rfft(cut) * 10 ** (self.decibels(name, hz) / 20), len(cut))


class Embedder:
    PAD, EDGE = 0.1, 0.02

    def __init__(self):
        from birdnetlib.analyzer import Analyzer

        with contextlib.redirect_stdout(io.StringIO()):
            self.net = Analyzer()

    @staticmethod
    def audio(path):
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-t", "90", "-ac", "1",
             "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, "<i2").astype(np.float32) / 32768

    def embed(self, cut):
        cut = cut[:3 * SR].astype(np.float32)
        cut = cut * (10 ** (-25 / 20) / np.sqrt(np.mean(cut ** 2, dtype=np.float64) + 1e-12))
        n = min(SR // 100, len(cut) // 4)
        ramp = np.linspace(0, 1, n)
        cut[:n] *= ramp
        cut[-n:] *= ramp[::-1]
        frame = np.zeros(3 * SR, np.float32)
        at = (len(frame) - len(cut)) // 2
        frame[at:at + len(cut)] = cut
        return np.asarray(self.net._return_embeddings([frame])[0], np.float32)

    def recording(self, path, spans):
        y = np.pad(self.audio(path), int(SR * self.PAD))
        wide, edges = [], []
        for on, off in spans:
            first = int(max(0, on - self.EDGE) * SR)
            last = int((off + self.EDGE) * SR)
            wide.append(y[first:last + 2 * int(SR * self.PAD)])
            edges.append(min(last - first, len(wide[-1]) - 2 * int(SR * self.PAD)))
        treat, pad = Treatment(wide), int(SR * self.PAD)
        return {name: np.mean([self.embed(treat(name, w)[pad:pad + n])
                               for w, n in zip(wide, edges)], axis=0) for name in TREATMENTS}


_worker = None


def start():
    global _worker
    _worker = Embedder()


def work(name, path, spans):
    np.savez_compressed(OUT / f"{name}.npz", **_worker.recording(path, spans))


def main():
    sys.path.insert(0, str(REPO / "crowgpt" / "src"))
    from crowgpt.progress import Run

    OUT.mkdir(parents=True, exist_ok=True)
    fresh = Recordings("fresh")
    corpus = Recordings("corpus", fresh.eligible_people, fresh.digests)
    jobs = [(f"{r['source']}-{r['ref']}", str(source(r)), i["calls"])
            for d in (fresh, corpus) for r, i in zip(d.rows, d.items)]
    jobs = [j for j in jobs if not (OUT / f"{j[0]}.npz").exists()]
    with Run("0327 audit re-embedding calls", ["embed"]).stage("embed") as stage:
        with ProcessPoolExecutor(3, initializer=start) as pool:
            for n, done in enumerate(as_completed([pool.submit(work, *j) for j in jobs]), 1):
                done.result()
                stage.update(n, len(jobs))


if __name__ == "__main__":
    main()
