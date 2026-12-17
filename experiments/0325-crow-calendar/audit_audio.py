"""Audit of 0325, sound side: how calls die away, whether a known stretch is recovered, and files posted twice.

    nice -n 10 pipelines/representation/.venv-birdnet/bin/python experiments/0325-crow-calendar/audit_audio.py

Uses the call meter under test. Nothing else is imported from the experiment.
"""

from __future__ import annotations

import pickle
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

from audit import DATA, OUT, REPO, Archive, season_side, same_people
from calls import HOP, SR, CallMeter

LIMIT_S = 300
PROBE_S = 60
PROBES = 150
STRETCH = 1.07
EXTRA_NOISE_DB = 6.0
LOUD = 25.0
WORKERS = 3
TARGET = OUT / "audit_audio.pkl"


def read(path: str, seconds: int = LIMIT_S) -> np.ndarray | None:
    source = Path(path) if Path(path).exists() else DATA / path.split("/data/")[-1]
    try:
        with sf.SoundFile(source) as stream:
            wave = stream.read(seconds * stream.samplerate, dtype="float32", always_2d=True).mean(1)
            return soxr.resample(wave, stream.samplerate, SR)
    except (RuntimeError, OSError):
        command = ["ffmpeg", "-nostdin", "-loglevel", "error", "-threads", "1", "-protocol_whitelist", "file,pipe",
                   "-i", str(source), "-vn", "-t", str(seconds), "-ar", str(SR), "-ac", "1", "-f", "f32le", "pipe:1"]
        wave = np.frombuffer(subprocess.run(command, capture_output=True, timeout=120).stdout, "<f4")
        return wave if len(wave) else None


def widths(job: tuple[int, str, list[float]]) -> dict | None:
    """For loud calls: width 6 and 15 dB down, and the time the sound takes to fall from 10 to 20 dB below peak."""
    ident, path, starts = job
    wave = read(path)
    if wave is None:
        return None
    meter = CallMeter(wave)
    level = meter.envelope.db
    out = {"narrow": [], "wide": [], "tail": [], "rise": []}
    for call in meter.calls():
        if call.snr < LOUD or not any(abs(call.start - s) < 0.02 for s in starts):
            continue
        peak, end, start = (int(round(t * SR / HOP)) for t in (call.peak_time, call.end, call.start))
        for name, drop in (("narrow", 6), ("wide", 15)):
            above = level >= level[peak] - drop
            out[name].append((meter._edge(above, peak, 1) - meter._edge(above, peak, -1) + 1) * 1000 * HOP / SR)
        after = np.flatnonzero(level[end:end + 200] <= level[peak] - 20)
        before = np.flatnonzero(level[max(0, start - 200):start][::-1] <= level[peak] - 20)
        out["tail"].append(after[0] * 1000 * HOP / SR if len(after) else np.nan)
        out["rise"].append(before[0] * 1000 * HOP / SR if len(before) else np.nan)
    if len(out["narrow"]) < 2:
        return None
    return {"id": ident, **{k: float(np.nanmedian(v)) if np.isfinite(v).any() else np.nan for k, v in out.items()}}


def median_length(wave: np.ndarray, speed: float = 1.0) -> float:
    kept = [c.duration_ms for c in CallMeter(wave).calls() if c.isolated and 60 <= c.duration_ms * speed <= 800
            and 1000 <= c.centroid_hz / speed <= 2400]
    return float(np.log2(np.median(kept))) if len(kept) >= 2 else np.nan


def probe(job: tuple[int, str]) -> dict | None:
    """Play the recording 7% slower, then instead raise its noise by 6 dB, and measure again."""
    ident, path = job
    wave = read(path, PROBE_S)
    if wave is None or len(wave) < 3 * SR:
        return None
    meter = CallMeter(wave)
    plain = median_length(wave)
    longer = median_length(soxr.resample(wave, SR, SR * STRETCH), 1 / STRETCH)
    quiet = np.ones(len(wave), bool)
    for start, end, _ in meter._spans():
        quiet[max(0, (start - 40) * HOP):(end + 60) * HOP] = False
    bed = wave[quiet]
    if len(bed) < SR:
        return None
    gain = np.sqrt(10 ** (EXTRA_NOISE_DB / 10) - 1)
    noisy = wave + gain * np.resize(np.roll(bed, len(bed) // 3), len(wave))
    return {"id": ident, "stretch": longer - plain, "noise": median_length(noisy) - plain}


def twin(job: tuple[str, str]) -> float | None:
    """Best correlation between the level curves of two files suspected to be the same recording."""
    waves = [read(p, 120) for p in job]
    if any(w is None for w in waves):
        return None
    curves = [CallMeter(w).envelope.db for w in waves]
    a, b = ((c - c.mean()) / c.std() for c in curves)
    size = min(len(a), len(b))
    size -= size // 5
    middle = a[(len(a) - size) // 2:][:size]
    middle = (middle - middle.mean()) / middle.std()
    scores = []
    for shift in range(0, len(b) - size + 1, 2):
        part = b[shift:shift + size]
        scores.append(float(middle @ (part - part.mean()) / (part.std() * size)))
    return max(scores)


def main() -> None:
    sys.path.insert(0, str(REPO / "crowgpt" / "src"))
    from crowgpt.progress import Run

    archive = Archive()
    rows = [r for r in archive.adults() if season_side(r) is not None]
    sides: dict = {}
    for r in rows:
        sides.setdefault(r["who"], set()).add(season_side(r))
    paired = [r for r in rows if len(sides[r["who"]]) == 2]
    held = [r for r in paired if r["half"] == "held_out"]
    picked = [held[i] for i in np.random.default_rng(11).permutation(len(held))[:PROBES]]
    links = same_people(archive)["recordings"]
    chosen = [links[i] for i in np.random.default_rng(12).permutation(len(links))[:40]]
    paths = {r["id"]: r["path"] for r in archive.catalog}
    stages = {"twins": (twin, [(paths[a], paths[b]) for a, b in chosen]),
              "strangers": (twin, [(paths[a], paths[chosen[(i + 1) % len(chosen)][1]]) for i, (a, _) in enumerate(chosen)]),
              "probe": (probe, [(r["id"], r["path"]) for r in picked]),
              "widths": (widths, [(r["id"], r["path"], r["starts"]) for r in paired])}
    out = {}
    run = Run("0325 audit of the crow calendar", list(stages))
    with ProcessPoolExecutor(WORKERS) as pool:
        for name, (work, jobs) in stages.items():
            with run.stage(name) as stage:
                out[name] = []
                for done, result in enumerate(pool.map(work, jobs, chunksize=4), 1):
                    out[name].append(result)
                    if done % 25 == 0 or done == len(jobs):
                        stage.update(done, len(jobs))
    TARGET.write_bytes(pickle.dumps(out, protocol=5))


if __name__ == "__main__":
    main()
