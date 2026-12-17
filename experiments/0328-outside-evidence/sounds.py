"""Cut every opening and the second before it, and measure both.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python -I \
      experiments/0328-outside-evidence/sounds.py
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
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "crowgpt" / "src"))

import numpy as np  # noqa: E402
import soundfile  # noqa: E402
from scipy.signal import butter, sosfiltfilt  # noqa: E402

from colony import OUT, Colony  # noqa: E402
from crowgpt.progress import Run  # noqa: E402

SR = 48000
CACHE = OUT / "sounds.npz"
LEVEL = 10 ** (-25 / 20)
GUARD, BEFORE = 0.3, 1.0
BROKEN = {"20210206_090000"}


def rms(y):
    return float(np.sqrt(np.mean(np.square(y, dtype=np.float64)) + 1e-14))


class Tape:
    """Random access to one multichannel recording."""

    def __init__(self, recording):
        self.name, self.path = recording.name, str(recording.path)
        self.channels = soundfile.info(self.path).channels

    def read(self, start, end):
        first, count = int(round(start * SR)), int(round((end - start) * SR))
        if self.name not in BROKEN:
            return soundfile.read(self.path, start=first, frames=count, dtype="float32", always_2d=True)[0]
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{start:.6f}", "-i", self.path,
             "-t", f"{end - start:.6f}", "-f", "s16le", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, "<i2").reshape(-1, self.channels).astype(np.float32) / 32768


class Shape:
    """Measurements of one clip that do not depend on its level."""

    LOW, HIGH, FFT, HOP = 300.0, 10000.0, 1024, 240
    EDGES = np.geomspace(LOW, HIGH, 11)
    NAMES = (["log_length", "log_peak", "log_centroid", "spread", "flatness", "log_f25", "log_f75",
              "harmonicity", "log_pitch", "pitch_change", "roughness", "attack", "middle", "crest"]
             + [f"band_{int(e)}" for e in EDGES[:-1]])

    def __init__(self, noise=None):
        self.freqs = np.fft.rfftfreq(self.FFT, 1 / SR)
        self.use = (self.freqs >= self.LOW) & (self.freqs <= self.HIGH)
        self.noise = self._frames(noise).mean(0) if noise is not None else 0.0

    def _cut(self, y):
        if len(y) < self.FFT:
            y = np.pad(y, (0, self.FFT - len(y)))
        starts = np.arange(0, len(y) - self.FFT + 1, self.HOP)
        return np.stack([y[s:s + self.FFT] for s in starts])

    def _frames(self, y):
        return np.abs(np.fft.rfft(self._cut(y) * np.hanning(self.FFT), axis=1)) ** 2

    def measure(self, y):
        power = np.maximum(self._frames(y) - self.noise, 0)[:, self.use] + 1e-12
        f, total = self.freqs[self.use], power.sum(0)
        share = total / total.sum()
        climb = np.cumsum(share)
        centroid = float(share @ f)
        bands = [share[(f >= a) & (f < b)].sum() for a, b in zip(self.EDGES[:-1], self.EDGES[1:])]
        harmonicity, pitch, change = self._pitch(y)
        energy = power.sum(1)
        when = np.linspace(0, 1, len(energy)) if len(energy) > 1 else np.array([0.5])
        return np.array([
            np.log(len(y) / SR), np.log(f[np.argmax(total)]), np.log(centroid),
            np.sqrt(share @ (f - centroid) ** 2) / centroid,
            np.exp(np.mean(np.log(share))) / np.mean(share),
            np.log(f[np.searchsorted(climb, 0.25)]), np.log(f[np.searchsorted(climb, 0.75)]),
            harmonicity, pitch, change, self._roughness(y),
            when[np.argmax(energy)], float(energy @ when / energy.sum()),
            np.log(energy.max() / energy.mean()), *np.log(np.array(bands) + 1e-4)])

    def _pitch(self, y):
        frames = self._cut(y)
        frames = (frames - frames.mean(1, keepdims=True)) * np.hanning(self.FFT)
        spectrum = np.fft.rfft(frames, 2 * self.FFT, axis=1)
        auto = np.fft.irfft(np.abs(spectrum) ** 2, axis=1)[:, :self.FFT]
        window = np.fft.irfft(np.abs(np.fft.rfft(np.hanning(self.FFT), 2 * self.FFT)) ** 2)[:self.FFT]
        auto = auto / (auto[:, :1] + 1e-12) / (window / window[0] + 1e-3)
        low, high = SR // 1600, SR // 150
        lag = low + np.argmax(auto[:, low:high], axis=1)
        strength = np.clip(auto[np.arange(len(auto)), lag], 0, 1)
        loud = (frames ** 2).sum(1)
        weight = loud * strength + 1e-12
        pitch = np.log(SR / lag)
        third = max(1, len(pitch) // 3)
        change = (np.average(pitch[-third:], weights=weight[-third:])
                  - np.average(pitch[:third], weights=weight[:third]))
        return float(np.average(strength, weights=loud + 1e-12)), float(np.average(pitch, weights=weight)), change

    @staticmethod
    def _roughness(y):
        step = SR // 1000
        envelope = np.sqrt(np.add.reduceat(y.astype(np.float64) ** 2, np.arange(0, len(y), step)) / step)
        envelope = envelope * np.hanning(len(envelope))
        power = np.abs(np.fft.rfft(envelope, 1024)) ** 2
        rate = np.fft.rfftfreq(1024, 1e-3)
        return float(np.log(power[(rate >= 30) & (rate <= 150)].sum() / power[rate < 30].sum() + 1e-6))


class Ear:
    """BirdNET on one clip centred in silence at a fixed level."""

    def __init__(self):
        from birdnetlib.analyzer import Analyzer

        with contextlib.redirect_stdout(io.StringIO()):
            self.net = Analyzer()

    def embed(self, clip):
        clip = clip[:3 * SR] * (LEVEL / rms(clip))
        fade = min(SR // 200, len(clip) // 4)
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        clip[:fade] *= ramp
        clip[-fade:] *= ramp[::-1]
        frame = np.zeros(3 * SR, np.float32)
        at = (len(frame) - len(clip)) // 2
        frame[at:at + len(clip)] = clip
        return np.asarray(self.net._return_embeddings([frame])[0], np.float32)


class Cutter:
    BAND = butter(4, [500, 8000], "bandpass", fs=SR, output="sos")

    def __init__(self, ear):
        self.ear = ear

    def cut(self, tape, label):
        begin = label.start - GUARD - BEFORE
        sound = tape.read(begin, label.end)
        band = sosfiltfilt(self.BAND, sound, axis=0)
        split, on = int(BEFORE * SR), int(round((GUARD + BEFORE) * SR))
        height = [20 * np.log10(rms(band[on:, c]) / rms(band[:split, c])) for c in range(sound.shape[1])]
        best = int(np.argmax(height))
        call, before = sound[on:, best], sound[:split, best]
        return {"height": height[best], "floor": 20 * np.log10(rms(band[:split, best])), "channel": best,
                "call_shape": Shape(before).measure(call), "before_shape": Shape().measure(before),
                "call_ear": self.ear.embed(call), "before_ear": self.ear.embed(before)}


_cutter = None


def start():
    global _cutter
    _cutter = Cutter(Ear())


def work(recording, labels):
    tape = Tape(recording)
    return [_cutter.cut(tape, x) for x in labels]


def main():
    openings = Colony().openings
    jobs = {}
    for i, o in enumerate(openings):
        jobs.setdefault(o.recording.name, []).append(i)
    chunks = [idx[a:a + 25] for idx in jobs.values() for a in range(0, len(idx), 25)]
    rows = [None] * len(openings)
    run = Run("0328 cutting opening calls", ["cut"])
    with run.stage("cut") as stage, ProcessPoolExecutor(3, initializer=start) as pool:
        futures = {pool.submit(work, openings[c[0]].recording, [openings[i].label for i in c]): c for c in chunks}
        done = 0
        for future in as_completed(futures):
            for i, row in zip(futures[future], future.result()):
                rows[i] = row
                done += 1
            stage.update(done, len(openings))
    np.savez_compressed(CACHE, keys=[o.key for o in openings],
                        **{k: np.array([r[k] for r in rows]) for k in rows[0]})
    print(len(rows), "openings cut")


if __name__ == "__main__":
    main()
