"""Index loud acoustic events, keeping eligibility checks separate from predictors."""

import hashlib
import json
import re
import sqlite3
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
from scipy.fft import rfft
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "data"
OUT = DATA / "experiments" / HERE.name
sys.path.insert(0, str(ROOT / "crowgpt/src"))
from crowgpt.progress import Run

MAIN = "american-crow"
SPECIES = (
    MAIN,
    "common-raven",
    "hooded-crow",
    "carrion-crow",
    "large-billed-crow",
    "rook",
    "eurasian-jackdaw",
)
SR = 16000
HOP = 160
FREQ = np.fft.rfftfreq(512, 1 / SR)
BAND = (FREQ >= 500) & (FREQ <= 4500)
WIN = np.hanning(512).astype("f")
NAMES = [
    "start",
    "end",
    "peak",
    "level",
    "snr",
    "width",
    "w6",
    "w12",
    "rise",
    "centroid",
    "spread",
    "entropy",
    "mode",
    "delta_hz",
    "delta_db",
    "centre_db",
    "centroid_sd",
    "mode_sd",
] + [f"band{i}" for i in range(16)]


def catalogue():
    con = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    items = {}
    for rid, path, rec, slug, t, u, p in con.execute("""
        SELECT r.id, file_path, recordist, slug, start_seconds,end_seconds,confidence
        FROM recordings r JOIN detections d ON d.recording_id=r.id
        WHERE downloaded=1 AND confidence>=.3 AND replace(lower(d.species),' ','-')=r.slug
        ORDER BY r.id, start_seconds"""):
        if slug not in SPECIES or not rec or not path:
            continue
        name = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", rec).casefold())
        if name in ("", "unknown", "anonymous", "anon"):
            continue
        who = hashlib.sha256(name.encode()).hexdigest()[:16]
        item = items.setdefault(
            rid,
            {
                "id": rid,
                "path": path,
                "who": who,
                "species": slug,
                "half": int(who, 16) % 2,
                "det": [],
            },
        )
        item["det"].append((t, u, p))
    con.close()
    return [r for r in items.values() if max(d[2] for d in r["det"]) >= 0.5]


def sound(path):
    with sf.SoundFile(path) as f:
        if not 7 <= len(f) / f.samplerate <= 300:
            return None
        y = f.read(dtype="float32", always_2d=True).mean(axis=1)
        return soxr.resample(y, f.samplerate, SR)


def power(y):
    frames = np.lib.stride_tricks.sliding_window_view(y, 512)[::HOP]
    return np.abs(rfft(frames * WIN, axis=1)[:, BAND]) ** 2


def events(P, drop=19):
    # A file-wide gate, no call detector that looks for a particular phrase ending.
    env = 10 * np.log10(np.maximum(uniform_filter1d(P.sum(1).astype("d"), 5), 1e-14))
    floor, top = np.percentile(env, [15, 99.5])
    thr = max(floor + 8, top - drop)
    a, b = np.where(np.diff(np.r_[0, env >= thr, 0]))[0].reshape(-1, 2).T
    breaks = np.flatnonzero(a[1:] - b[:-1] >= 8) + 1
    if len(a):
        a, b = a[np.r_[0, breaks]], b[np.r_[breaks - 1, -1]]
    out = []
    for i, j in zip(a, b):
        if j - i < 6:
            continue
        # Other energy events interrupt quiet flanks even if unsuitable for classification.
        if not 12 <= j - i <= 95:
            out.append([i, j, (i + j) // 2, env[i:j].max(), 0] + [0] * (len(NAMES) - 5))
            continue
        q = P[i:j]
        energy = q.sum(1)
        pk = np.argmax(np.convolve(energy, np.ones(10), mode="valid"))
        # Exactly 10 frames, ~122 ms raw support. No padding or time stretching.
        patch = q[pk : pk + 10].astype("d") + 1e-16
        prob = patch / patch.sum(1, keepdims=True)
        hz = prob @ FREQ[BAND]
        mode = FREQ[BAND][np.argmax(prob, axis=1)]
        avg = prob.mean(0)
        level = 10 * np.log10(patch.sum() / 10)
        db = 10 * np.log10(patch.sum(1))
        high = env[i:j].max()
        bands = np.log10(avg[:128].reshape(16, 8).sum(1) + 1e-6)
        out.append(
            [
                i,
                j,
                i + pk + 5,
                level,
                level - floor,
                j - i,
                sum(env[i:j] >= high - 6),
                sum(env[i:j] >= high - 12),
                (pk + 5) / (j - i),
                hz.mean(),
                np.sqrt(avg @ (FREQ[BAND] - hz.mean()) ** 2),
                -avg @ np.log(avg),
                mode.mean(),
                hz[5:].mean() - hz[:5].mean(),
                db[5:].mean() - db[:5].mean(),
                db[3:7].mean() - db.mean(),
                hz.std(),
                mode.std(),
                *bands,
            ]
        )
    return np.array(out, dtype="f").reshape(-1, len(NAMES)), env.astype("f")


def scan(r):
    try:
        path = Path(r["path"])
        if not path.exists():
            path = DATA / str(path).split("/data/")[-1]
        y = sound(str(path))
        if y is None:
            return "duration"
        sha = hashlib.sha256(y.tobytes()).hexdigest()
        x, env = events(power(y))
        return {**r, "path": str(path), "sha": sha, "x": x, "env": env}
    except (RuntimeError, OSError, ValueError) as exc:
        return "error " + type(exc).__name__


def main():
    import pickle
    from collections import Counter

    OUT.mkdir(exist_ok=True, parents=True)
    jobs = catalogue()
    counts = Counter()
    seen = set()
    run = Run("0138 acoustic event index", ["decode"])
    with run.stage("decode") as stage, ProcessPoolExecutor(12) as pool:
        stage.update(0, len(jobs))
        for k, r in enumerate(pool.map(scan, jobs, chunksize=5), 1):
            if isinstance(r, str):
                counts[r] += 1
            elif r["sha"] in seen:
                counts["duplicate"] += 1
            else:
                seen.add(r["sha"])
                counts[r["species"]] += 1
                with (OUT / f"{r['id']}.pkl").open("wb") as f:
                    pickle.dump(r, f, protocol=5)
            if k % 200 == 0 or k == len(jobs):
                stage.update(k, len(jobs), extra=f"{len(seen)} indexed")
    print(counts)
    (OUT / "counts.json").write_text(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
