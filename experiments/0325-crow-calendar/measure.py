"""Measure the calls of every recording in the catalog. Reads no date and no place."""

from __future__ import annotations

import os
import pickle
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

from calls import SR, CallMeter
from catalog import DATA, OUT, REPO, load

PARTS = OUT / "parts"
CHUNK = 200
LIMIT_S = 300
WORKERS = 2


class Audio:
    @staticmethod
    def resolve(path: str) -> Path:
        direct = Path(path)
        return direct if direct.exists() else DATA / path.split("/data/")[-1]

    @classmethod
    def read(cls, path: str, rate: int = SR) -> np.ndarray:
        source = cls.resolve(path)
        try:
            with sf.SoundFile(source) as stream:
                wave = stream.read(LIMIT_S * stream.samplerate, dtype="float32", always_2d=True).mean(1)
                return soxr.resample(wave, stream.samplerate, rate)
        except (RuntimeError, OSError, ValueError):
            command = ["ffmpeg", "-nostdin", "-loglevel", "error", "-threads", "1", "-protocol_whitelist", "file,pipe",
                       "-i", str(source), "-vn", "-t", str(LIMIT_S), "-ar", str(rate), "-ac", "1", "-f", "f32le", "pipe:1"]
            return np.frombuffer(subprocess.run(command, capture_output=True, timeout=120, check=True).stdout, "<f4")


def measure(row: dict) -> dict:
    try:
        wave = Audio.read(row["path"])
        meter = CallMeter(wave)
        return {"id": row["id"], "seconds": len(wave) / SR, "calls": meter.table(), "quiet": meter.quiet()}
    except (subprocess.SubprocessError, RuntimeError, OSError, ValueError, IndexError) as error:
        return {"id": row["id"], "error": f"{type(error).__name__}: {error}"[:200]}


def results() -> dict[int, dict]:
    return {r["id"]: r for path in sorted(PARTS.glob("*.pkl")) for r in pickle.loads(path.read_bytes())}


def main(reverse: bool = False) -> None:
    sys.path.insert(0, str(REPO / "crowgpt" / "src"))
    from crowgpt.progress import Run

    PARTS.mkdir(parents=True, exist_ok=True)
    rows = load()
    with Run(f"0325 crow calendar calls{' from the end' * reverse}", ["measure"]).stage("measure") as stage, ProcessPoolExecutor(1 if reverse else WORKERS) as pool:
        starts = range(0, len(rows), CHUNK)
        for done, first in enumerate(reversed(starts) if reverse else starts, 1):
            target = PARTS / f"{first:05d}.pkl"
            if not target.exists():
                block = list(pool.map(measure, rows[first:first + CHUNK], chunksize=4))
                partial = target.with_suffix(f".{os.getpid()}.tmp")
                partial.write_bytes(pickle.dumps(block, protocol=5))
                partial.replace(target)
            stage.update(done, len(starts))
    failed = [r for r in results().values() if "error" in r]
    print(len(rows), "recordings,", len(failed), "failed", flush=True)


if __name__ == "__main__":
    main(reverse="--from-end" in sys.argv)
