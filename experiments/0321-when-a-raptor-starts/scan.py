"""0321 part 1: a species and level timeline for every recording, shared with later experiments.

    pipelines/representation/.venv-birdnet/bin/python \
        experiments/0321-when-a-raptor-starts/scan.py [catalogue|long|other|all]

Output and format: data/experiments/0321-when-a-raptor-starts/timelines/FORMAT.md
"""

from __future__ import annotations

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import hashlib
import json
import sqlite3
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

import birdnetlib
import numpy as np
from scipy.signal import butter, sosfilt

REPO = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT = DATA_DIR / "experiments" / "0321-when-a-raptor-starts"
TIMELINES = OUT / "timelines"
EMBEDDINGS = OUT / "embeddings"
CATALOGUE_0119 = DATA_DIR / "experiments" / "0119-call-consequences" / "catalogue.json"
MODELS = Path(birdnetlib.__file__).parent / "models" / "analyzer"

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

SR = 48000
WINDOW_S = 3.0
HOP_S = 1.5
MIN_TAIL_S = 1.5
FRAME_S = 0.05
MAX_READ_S = 1800.0
MAX_OTHER_READ_S = 300.0
CONF_FLOOR = 0.1
LOW_FLOOR = 0.03
WORKERS = int(os.environ.get("WORKERS", 3))
BANDS = {"low": (100.0, 700.0), "crow": (700.0, 4500.0), "high": (4500.0, 12000.0)}

OTHER_CORVUS = (
    "common-raven", "hooded-crow", "carrion-crow", "rook", "large-billed-crow", "torresian-crow",
    "house-crow", "pied-crow", "australian-raven", "fish-crow", "forest-raven", "little-raven",
    "slender-billed-crow", "brown-necked-raven", "chihuahuan-raven", "fan-tailed-raven",
    "white-necked-raven", "western-hooded-crow", "cape-crow", "sinaloa-crow",
)


@dataclass(frozen=True)
class Job:
    id: int
    path: str
    read_s: float = MAX_READ_S


class BirdNet:
    """The stock BirdNET 2.4 graph, keeping scores and the penultimate layer from one pass."""

    def __init__(self):
        import tflite_runtime.interpreter as tflite

        self.net = tflite.Interpreter(
            model_path=str(MODELS / "BirdNET_GLOBAL_6K_V2.4_Model_FP32.tflite"), num_threads=1)
        self.net.allocate_tensors()
        self.input = self.net.get_input_details()[0]["index"]
        self.output = self.net.get_output_details()[0]["index"]

    def __call__(self, window: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        self.net.set_tensor(self.input, window[None].astype(np.float32))
        self.net.invoke()
        logits = np.clip(self.net.get_tensor(self.output)[0], -15, 15)
        return 1 / (1 + np.exp(-logits)), self.net.get_tensor(self.output - 1)[0].copy()


class Timeline:
    """One recording's windows: what BirdNET hears, and how loud each band is."""

    def __init__(self, audio: np.ndarray):
        self.audio = audio
        self.seconds = len(audio) / SR
        step = int(HOP_S * SR)
        self.starts = np.arange(0, max(1, len(audio) - int(MIN_TAIL_S * SR) + 1), step)

    def window(self, start: int) -> np.ndarray:
        piece = self.audio[start:start + int(WINDOW_S * SR)]
        return np.pad(piece, (0, int(WINDOW_S * SR) - len(piece)))

    def frames(self) -> np.ndarray:
        hop = int(FRAME_S * SR)
        n = len(self.audio) // hop
        signals = [self.audio] + [
            sosfilt(butter(4, edges, btype="band", fs=SR, output="sos"), self.audio) for edges in BANDS.values()]
        power = [np.mean(s[:n * hop].reshape(n, hop).astype(np.float64) ** 2, axis=1) for s in signals]
        return np.stack([10 * np.log10(p + 1e-14) for p in power], axis=1).astype(np.float32)

    def levels(self, frames: np.ndarray) -> dict[str, np.ndarray]:
        per_window = int(round(WINDOW_S / FRAME_S))
        out = {k: np.full(len(self.starts), np.nan, np.float32)
               for k in ("rms_db", "low_rms_db", "crow_rms_db", "high_rms_db", "noise_p10_db", "crow_noise_p10_db")}
        zero = np.zeros(len(self.starts), np.float32)
        for i, start in enumerate(self.starts):
            block = frames[int(round(start / SR / FRAME_S)):][:per_window]
            if len(block):
                means = 10 * np.log10(np.mean(10 ** (block / 10), axis=0))
                for name, value in zip(("rms_db", "low_rms_db", "crow_rms_db", "high_rms_db"), means):
                    out[name][i] = value
                out["noise_p10_db"][i] = np.percentile(block[:, 0], 10)
                out["crow_noise_p10_db"][i] = np.percentile(block[:, 2], 10)
            zero[i] = np.mean(np.abs(self.audio[start:start + int(WINDOW_S * SR)]) < 1e-5)
        return out | {"zero_frac": zero}


class Scanner:
    """Writes one timeline and one embedding file per recording; safe to restart."""

    net: BirdNet | None = None

    @classmethod
    def start_worker(cls):
        cls.net = BirdNet()

    @staticmethod
    def decode(path: str, read_s: float = MAX_READ_S) -> np.ndarray:
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-t", str(read_s), "-i", path, "-vn",
             "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32)

    @classmethod
    def scan(cls, job: Job) -> tuple[int, str | None]:
        target = TIMELINES / f"r{job.id}.npz"
        if target.exists():
            return job.id, None
        try:
            audio = cls.decode(job.path, job.read_s)
        except subprocess.CalledProcessError as error:
            return job.id, f"decode: {error.stderr.decode(errors='replace')[:200]}"
        if len(audio) < 2 * WINDOW_S * SR:
            return job.id, "shorter than two windows"
        line = Timeline(audio)
        rows, vectors = [], []
        for i, start in enumerate(line.starts):
            scores, vector = cls.net(line.window(start))
            rows += [(i, s, scores[s]) for s in np.flatnonzero(scores >= LOW_FLOOR)]
            vectors.append(vector.astype(np.float16))
        table = np.array(rows, dtype=np.float64).reshape(-1, 3)
        strong = table[:, 2] >= CONF_FLOOR
        frames = line.frames()
        payload = {
            "recording_id": job.id, "duration_s": np.float32(line.seconds),
            "start": (line.starts / SR).astype(np.float32),
            "window": table[strong, 0].astype(np.int32), "species": table[strong, 1].astype(np.int16),
            "confidence": table[strong, 2].astype(np.float32),
            "faint_window": table[~strong, 0].astype(np.int32), "faint_species": table[~strong, 1].astype(np.int16),
            "faint_confidence": table[~strong, 2].astype(np.float32),
            "frame_db": frames.astype(np.float16),
            "audio_md5": hashlib.md5((audio * 32767).astype(np.int16).tobytes()).hexdigest(),
            **line.levels(frames),
        }
        cls.save(EMBEDDINGS / f"r{job.id}.npy", lambda f: np.save(f, np.stack(vectors)))
        cls.save(target, lambda f: np.savez_compressed(f, **payload))
        return job.id, None

    @staticmethod
    def save(path: Path, write):
        partial = path.with_suffix(path.suffix + ".part")
        with open(partial, "wb") as handle:
            write(handle)
        partial.replace(path)


class JobList:
    """Which recordings to scan, in three parts of falling priority."""

    def __init__(self):
        self.db = sqlite3.connect(f"file:{DATA_DIR / 'corvid.db'}?mode=ro", uri=True)

    def catalogue(self) -> list[Job]:
        return [Job(int(r["id"]), r["path"]) for r in json.loads(CATALOGUE_0119.read_text())]

    def long(self) -> list[Job]:
        return self.select(("american-crow",), "duration_seconds > 300")

    def other(self) -> list[Job]:
        return self.select(OTHER_CORVUS, "duration_seconds >= 24", MAX_OTHER_READ_S)

    def select(self, slugs: tuple[str, ...], condition: str, read_s: float = MAX_READ_S) -> list[Job]:
        marks = ",".join("?" * len(slugs))
        rows = self.db.execute(
            f"""SELECT id, file_path, content_sha256 FROM recordings
                WHERE downloaded = 1 AND slug IN ({marks}) AND {condition}
                AND id IN (SELECT recording_id FROM detections) ORDER BY id""", slugs)
        jobs, seen = [], set()
        for rid, raw, sha in rows:
            path = self.resolve(raw)
            if path is None or (sha and sha in seen):
                continue
            seen.add(sha)
            jobs.append(Job(int(rid), str(path), read_s))
        return jobs

    @staticmethod
    def resolve(raw: str | None) -> Path | None:
        if not raw:
            return None
        path = Path(raw)
        if path.exists():
            return path
        moved = DATA_DIR / raw.split("/data/", 1)[1] if "/data/" in raw else None
        return moved if moved and moved.exists() else None


def main():
    parts = ["catalogue", "long", "other"]
    wanted = sys.argv[1] if len(sys.argv) > 1 else "all"
    parts = parts if wanted == "all" else [wanted]
    for folder in (TIMELINES, EMBEDDINGS):
        folder.mkdir(parents=True, exist_ok=True)
    labels = (MODELS / "BirdNET_GLOBAL_6K_V2.4_Labels.txt").read_text().splitlines()
    (TIMELINES / "species.json").write_text(json.dumps(labels, ensure_ascii=False))
    run = Run("0321 species timelines", parts)
    jobs, failures = JobList(), {}
    for part in parts:
        with run.stage(part) as stage, ProcessPoolExecutor(WORKERS, initializer=Scanner.start_worker) as pool:
            todo = getattr(jobs, part)()
            futures = [pool.submit(Scanner.scan, job) for job in todo]
            stage.update(0, len(todo))
            for done, future in enumerate(as_completed(futures), 1):
                rid, error = future.result()
                if error:
                    failures[f"r{rid}"] = error
                if done % 10 == 0 or done == len(todo):
                    stage.update(done, len(todo), extra=f"{len(failures)} failed")
        (OUT / f"scanned_{part}.json").write_text(json.dumps([j.id for j in todo]))
        (OUT / "scan_failures.json").write_text(json.dumps(failures, indent=1))
        run.note(f"{part}: {len(todo)} recordings, {len(failures)} failures so far")


if __name__ == "__main__":
    main()
