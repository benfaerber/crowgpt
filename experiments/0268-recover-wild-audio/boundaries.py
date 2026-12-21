"""A time-shift estimate from a subset of boundaries. No call classifier."""

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from link import ARCHIVE, OUT, by
from marked import Run, read
from scipy.signal import butter, sosfilt

SR = 16000
STEP = 80
HZ = SR // STEP
EDGE = np.arange(3, 20)
SOS = butter(5, [400, 5000], fs=SR, btype="bandpass", output="sos")


def envelope(ref):
    p = ARCHIVE / f"{ref}.mp3"
    cache = OUT / "envelope" / (ref + ".npz")
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    if cache.exists():
        with np.load(cache, allow_pickle=False) as z:
            if str(z["sha"]) == digest:
                return ref, z["db"]
    y = read({"path": p}, SR)
    wave = sosfilt(SOS, y)
    power = np.square(wave[: len(wave) // STEP * STEP]).reshape(-1, STEP).mean(axis=1)
    # Each value is centered on an integer time index.
    env = np.convolve(np.pad(power, 2, mode="edge"), np.ones(4) / 4, mode="valid")
    db = 10 * np.log10(env + max(np.percentile(env, 95) * 1e-5, 1e-14))
    assert np.isfinite(db).all()
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez(cache, sha=digest, db=db)
    return ref, db


def sample(dev=True):
    files = [
        r for r in json.loads((OUT / "files.json").read_text()) if r.get("dev") == dev
    ]
    ids = sorted(by(files, "ref"))
    arrays = {}
    with (
        Run(
            "0268 align " + ("development" if dev else "validation"), ["Envelopes"]
        ).stage("Envelopes") as st,
        ProcessPoolExecutor(max_workers=4) as ex,
    ):
        for j, (ref, y) in enumerate(ex.map(envelope, ids), 1):
            arrays[ref] = y
            st.update(j, len(ids))
    return files, arrays


def bounds(f):
    return np.rint(
        np.array([[v["t"], v["t"] + v["dur"]] for v in f["events"]]) * HZ
    ).astype(int)


def contrast(db):
    # Index by a boundary. Smaller out-of-clip windows are not measurable.
    s = np.r_[0.0, np.cumsum(db)]
    x = np.arange(EDGE[-1], len(db) - EDGE[-1])
    jump = np.full(len(db), np.nan)
    jump[x] = (
        s[x + EDGE[-1] + 1] - s[x + EDGE[0]] - s[x - EDGE[0] + 1] + s[x - EDGE[-1]]
    ) / len(EDGE)
    return jump


def evidence(jump, t):
    z = jump[t.clip(0, len(jump) - 1)]
    return z * np.array([1, -1])


def optimize(jump, b, radius=1.0, center=0.0, penalty=0.0):
    lags = np.arange(round((center - radius) * HZ), round((center + radius) * HZ) + 1)
    t = b[None, :, :] + lags[:, None, None]
    ev = evidence(jump, t)
    score = np.nan_to_num(ev).mean(axis=(1, 2)) - penalty * abs(lags / HZ - center)
    score[(t[:, 0, 0] < 0) | (t[:, -1, 1] >= len(jump))] = -np.inf
    if np.isneginf(score).all():
        return None
    i = score.argmax()
    return int(lags[i]), float(score[i])
