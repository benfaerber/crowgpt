"""Cut isolated calls, and equally long background, out of every labelled recording.

  nice -n 10 pipelines/representation/.venv-birdnet/bin/python -I \
      experiments/0327-fresh-witnesses/extract.py
"""

import contextlib
import hashlib
import io
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

os.environ.update(CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import librosa  # noqa: E402
import numpy as np  # noqa: E402

from fetch import Audio  # noqa: E402
from labels import Sample  # noqa: E402
from witnesses import OUT, REPO  # noqa: E402

sys.path.insert(0, str(REPO / "experiments" / "0128-flying-vs-perched-caller"))
import extract_archives as prior  # noqa: E402

from crowgpt.progress import Run  # noqa: E402

ITEMS = OUT / "items"
SR, SR_LOW, SECONDS = 48000, 22050, 90
CROW, OTHER, CALLS = 0.25, 0.05, 8
CLEAR, APART = 0.1, 0.3
LEVEL = 10 ** (-25 / 20)


def rms(y):
    return float(np.sqrt(np.mean(np.square(y), dtype=np.float64) + 1e-12))


def decode(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-t", str(SECONDS),
         "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
        capture_output=True, check=True, timeout=300).stdout
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768, hashlib.sha256(raw).hexdigest()


class Ear:
    """BirdNET on arrays in memory: species per window, and embeddings."""

    def __init__(self):
        from birdnetlib.analyzer import Analyzer

        with contextlib.redirect_stdout(io.StringIO()):
            self.net = Analyzer()
        self.count_head = prior.joblib.load(prior.COUNT_HEAD_PATH)
        names = [label.partition("_") for label in self.net.labels]
        self.is_crow = np.array([prior.exp126._is_corvus(n[2], n[0]) for n in names])

    def species(self, window):
        scores = self.net.predict(window)[0]
        return float(scores[self.is_crow].max()), bool((scores[~self.is_crow] >= OTHER).any())

    def embed(self, window):
        return np.asarray(self.net._return_embeddings([window])[0], dtype=np.float32)

    def several(self, window):
        return float(self.count_head.predict_proba(self.embed(window)[None])[0, 1])


class Cutter:
    """Turns a stretch of sound into the two representations, at one fixed level."""

    def __init__(self, ear, y, y_low):
        self.ear, self.y, self.low = ear, y, y_low

    def measure(self, on, off):
        low = self.low[int(on * SR_LOW):int(off * SR_LOW)]
        return prior.exp103.extract_caw_44d(low, SR_LOW)

    def embed(self, on, off):
        cut = self.y[int(max(0, on - 0.02) * SR):int((off + 0.02) * SR)].copy()
        cut = cut[:3 * SR] * (LEVEL / rms(cut))
        fade = min(SR // 100, len(cut) // 4)
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        cut[:fade] *= ramp
        cut[-fade:] *= ramp[::-1]
        frame = np.zeros(3 * SR, dtype=np.float32)
        start = (len(frame) - len(cut)) // 2
        frame[start:start + len(cut)] = cut
        return self.ear.embed(frame)

    def both(self, spans):
        return (np.array([self.measure(*s) for s in spans], dtype=np.float32),
                np.array([self.embed(*s) for s in spans], dtype=np.float32))


class Envelope:
    """Crow-band level through the recording, for call height and quiet places."""

    HOP = 0.01

    def __init__(self, y_low):
        b, a = prior.butter(4, [700 / (SR_LOW / 2), 4500 / (SR_LOW / 2)], btype="band")
        band = prior.filtfilt(b, a, y_low).astype(np.float32)
        hop = int(self.HOP * SR_LOW)
        self.level = librosa.feature.rms(y=band, frame_length=2 * hop, hop_length=hop)[0]
        self.rate = SR_LOW / hop
        self.floor = float(np.percentile(self.level, 10)) + 1e-7

    def height(self, on, off):
        part = self.level[int(on * self.rate):max(int(off * self.rate), int(on * self.rate) + 1)]
        return 20 * np.log10(rms(part) / self.floor)

    def quiet(self, lengths, calls, avoid):
        """The quietest place for each length, clear of calls, of crow windows if possible."""
        for blocked in (calls + avoid, calls):
            free = np.ones(len(self.level), bool)
            for on, off in blocked:
                free[max(0, int((on - APART) * self.rate)):int((off + APART) * self.rate) + 1] = False
            chosen = []
            for length in lengths:
                n = int(np.ceil(length * self.rate))
                if n >= len(free):
                    break
                total = np.convolve(self.level, np.ones(n), "valid")
                usable = np.convolve(free, np.ones(n), "valid") >= n
                if not usable.any():
                    break
                at = int(np.argmin(np.where(usable, total, np.inf)))
                free[at:at + n] = False
                chosen.append((at / self.rate, at / self.rate + length))
            if len(chosen) == len(lengths):
                return chosen, blocked is not calls
        return chosen, False


class Recording:
    def __init__(self, ear, path):
        self.ear = ear
        self.y, self.digest = decode(path)
        self.low = librosa.resample(self.y, orig_sr=SR, target_sr=SR_LOW).astype(np.float32)

    def windows(self):
        for start in range(0, int(len(self.y) / SR), 3):
            part = self.y[start * SR:(start + 3) * SR]
            if len(part) < 1.5 * SR:
                continue
            frame = np.pad(part, (0, 3 * SR - len(part)))
            yield (float(start), start + len(part) / SR), frame, *self.ear.species(frame)

    @staticmethod
    def pick(calls):
        ends = sorted((c["onset"], c["offset"]) for c in calls)

        def clear(c):
            gaps = [max(c["onset"] - off, on - c["offset"]) for on, off in ends
                    if (on, off) != (c["onset"], c["offset"])]
            return min(gaps, default=9.0) >= CLEAR

        ranked = sorted(calls, key=lambda c: (not clear(c), -c["snr"]))[:CALLS]
        return sorted(((c["onset"], c["offset"]) for c in ranked))

    def analyse(self):
        found = [w for w in self.windows()]
        crows = [w for w in found if w[2] >= CROW]
        if not crows:
            return {"error": "no crow"}
        used = [w for w in crows if not w[3]] or crows
        segment = prior.exp103.segment_caws_in_windows
        calls = segment(self.low, SR_LOW, [w[0] for w in used], max_caws=40)
        if not calls:
            return {"error": "no call cut"}
        spans = self.pick(calls)
        everything = segment(self.low, SR_LOW, [w[0] for w in found], max_caws=10_000)
        envelope = Envelope(self.low)
        quiet, outside = envelope.quiet(
            [off - on for on, off in spans],
            [(c["onset"], c["offset"]) for c in everything + calls], [w[0] for w in crows])
        cutter = Cutter(self.ear, self.y, self.low)
        measures, embeddings = cutter.both(spans)
        result = {
            "digest": self.digest, "seconds": len(self.y) / SR, "pure": not used[0][3],
            "n_calls": len(calls), "calls": np.array(spans),
            "measures": measures, "embeddings": embeddings,
            "height": np.array([envelope.height(*s) for s in spans]),
            "width": np.array([prior.compute_caw_fwhm(self.low, SR_LOW, *s) for s in spans]),
            "several": float(np.mean([self.ear.several(w[1]) for w in used[:10]])),
            "quiet": np.array(quiet).reshape(-1, 2), "quiet_outside_crow": outside,
        }
        if quiet:
            result["quiet_measures"], result["quiet_embeddings"] = cutter.both(quiet)
        return result


def key(row):
    return f"{row['source']}-{row['ref']}"


_ear = None


def start():
    global _ear
    _ear = Ear()


def work(name, path):
    target = ITEMS / f"{name}.npz"
    try:
        result = Recording(_ear, path).analyse()
    except Exception as problem:  # noqa: BLE001
        result = {"error": f"{type(problem).__name__}: {str(problem)[:120]}"}
    np.savez_compressed(target, **result)
    return result.get("error")


def main():
    ITEMS.mkdir(parents=True, exist_ok=True)
    fresh = Sample("fresh").eligible()
    rows = Sample("corpus").eligible(Sample("fresh").people()) + fresh
    jobs = [(key(r), Audio.path(r)) for r in rows]
    jobs = [(k, p) for k, p in jobs if p and not (ITEMS / f"{k}.npz").exists()]
    print(len(rows), "labelled,", len(jobs), "to cut")
    run = Run("0327 cutting calls and background", ["cut"])
    errors = {}
    with run.stage("cut") as stage, ProcessPoolExecutor(3, initializer=start) as pool:
        futures = {pool.submit(work, k, p): k for k, p in jobs}
        for i, done in enumerate(as_completed(futures), 1):
            if done.result():
                errors[done.result()] = errors.get(done.result(), 0) + 1
            stage.update(i, len(jobs), extra=f"{sum(errors.values())} without a call")
    print(errors)


if __name__ == "__main__":
    main()
