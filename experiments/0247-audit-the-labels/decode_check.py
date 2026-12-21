"""Compare a full sequential decode to the actual cached seek patches."""

import hashlib
import os
import pickle
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0242-sound-beyond-level"))
from reviewed import DATA, LENGTH, SR, B, Run, by, data, file_path, represent, strongest

OUT = DATA / "experiments" / HERE.name
SHIFTS = range(-5, 6)


def sample(y, rate):
    if not len(y):
        return
    x = soxr.resample(y, rate, SR)
    z = strongest(x)
    if z is None:
        return
    j, level = z
    p = x[j : j + LENGTH]
    return {
        "sha": hashlib.sha256(p.tobytes()).hexdigest(),
        "pos": j,
        "level": level,
        "p": p,
    }


def corr(x, y):
    return np.dot(x, y) / max(np.linalg.norm(x) * np.linalg.norm(y), 1e-12)


def sequential(path, times):
    out = {}
    with sf.SoundFile(path) as f:
        rate = f.samplerate
        for a in sorted(times):
            while f.tell() < a * rate:
                m = min(rate * 15, rate * a - f.tell())
                if len(f.read(m, dtype="float32")) < m:
                    return out
            if f.tell() != a * rate:
                break
            z = sample(f.read(rate, dtype="float32", always_2d=True).mean(1), rate)
            if z is not None:
                out[a] = z
    return out


def alternative(path, times):
    # Decoding all the way from zero avoids compressed-frame seeks.
    with sf.SoundFile(path) as f:
        rate = f.samplerate
    raw = subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            str(path),
            "-t",
            str(max(times) + 1),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(rate),
            "-f",
            "f32le",
            "pipe:1",
        ],
        timeout=180,
        check=True,
        capture_output=True,
    ).stdout
    x = np.frombuffer(raw, dtype="<f4")
    return {
        a: v
        for a in times
        if (v := sample(x[a * rate : (a + 1) * rate], rate)) is not None
    }


def reread(path, start):
    with sf.SoundFile(path) as f:
        rate = f.samplerate
        a = max(0, start - 1)
        f.seek(a * rate)
        return sample(
            f.read((start + 1 - a) * rate, dtype="float32", always_2d=True).mean(1)[
                (start - a) * rate :
            ],
            rate,
        )


def job(rows):
    path = file_path(rows[0]["path"])
    mixed = len({r["beg"] for r in rows if r["crow"]}) == 2
    times = {
        r["start"] + d
        for r in rows
        for d in (SHIFTS if mixed else [0])
        if r["start"] + d >= 0
    }
    q = sequential(path, times)
    prev = {r["start"]: r for r in rows}
    for t, z in q.items():
        old = prev.get(t)
        if old:
            z["exact"] = old["sha"] == z["sha"]
            if not z["exact"]:
                cached = reread(path, t)
                z["seek_reproduced"] = cached["sha"] == old["sha"]
                z["sim"] = corr(cached["p"], z["p"])
                z["pos_diff"] = (z["pos"] - old["pos"]) / SR
        z["x"] = old["x"] if old and z["exact"] else represent(z["p"])
        # Keep a small waveform for duplicate screening.
        z["wave"] = soxr.resample(z.pop("p"), SR, 8000)
    other = {}
    if mixed:
        other = alternative(path, list(prev))
        for t, v in other.items():
            v["x"] = represent(v["p"])
            if t in q:
                v["sim"] = corr(soxr.resample(v["p"], SR, 8000), q[t]["wave"])
            v.pop("p")
    return rows[0]["id"], (q, other)


def cached():
    return pickle.loads((OUT / "decoded.pkl").read_bytes())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    g, _ = data()
    jobs = list(by(g, "id").values())
    jobs.sort(key=lambda h: -max(v["start"] for v in h))
    out = {}
    with (
        Run("0247 reviewed audio audit", ["read"]).stage("read") as stage,
        ProcessPoolExecutor(3, initializer=B.init) as pool,
    ):
        for i, f in enumerate(as_completed([pool.submit(job, h) for h in jobs]), 1):
            k, val = f.result()
            out[k] = val
            if i % 20 == 0 or i == len(jobs):
                stage.update(i, len(jobs))
    dest = OUT / "decoded.pkl"
    tmp = dest.with_suffix(".new")
    tmp.write_bytes(pickle.dumps(out, protocol=5))
    tmp.replace(dest)


if __name__ == "__main__":
    main()
