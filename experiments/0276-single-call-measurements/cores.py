"""Identical short inputs for all conditions. No text or labels enter measurement."""

import contextlib
import hashlib
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import soundfile as sf
import soxr
from library import CACHE, CAP, HERE, OUT, catalog, path
from scipy.fft import dct
from scipy.signal import butter, sosfilt

# isort: split
from features import SR, Run, detect, power

N = round(0.16 * SR)
PASS = butter(5, [400, 5000], btype="bandpass", fs=SR, output="sos")
assert SR == 16000
EDGE = np.ones(N)
EDGE[:160] = np.linspace(0, 1, 160)
EDGE[-160:] = EDGE[:160][::-1]


def init():
    global ENCODER, CROWS
    from birdnetlib.analyzer import Analyzer

    with open(os.devnull, "w") as devnull, contextlib.redirect_stdout(devnull):
        ENCODER = Analyzer()
    CROWS = np.array([s.lower().startswith("corvus ") for s in ENCODER.labels])
    assert CROWS.sum() >= 10


def detector(y, center):
    n = 3 * SR
    i = min(max(0, round(center * SR) - n // 2), max(0, len(y) - n))
    wave = np.zeros(n)
    part = y[i : i + n]
    wave[: len(part)] = part
    v = ENCODER.predict(soxr.resample(wave, SR, 48000))[0]
    return [v[CROWS].max(), v[~CROWS].max()]


def embedding(x):
    a = x * EDGE
    a *= 0.03 / (np.mean(a * a) ** 0.5 + 1e-12)
    w = soxr.resample(a, SR, 48000)
    inp = np.tile(np.pad(w, 20160), 3)
    assert len(inp) == 144000
    h = ENCODER._return_embeddings(inp[None, :].astype("f"))[0].copy()
    return h / max(np.linalg.norm(h), 1e-12)


def tone(z):
    # Cepstrum plus temporal shape without absolute signal level.
    frames = np.lib.stride_tricks.sliding_window_view(z, 400)[::160]
    P = np.abs(np.fft.rfft(frames * np.hanning(400), n=800))[:, 20:250] ** 2
    b = P.reshape(len(P), 46, 5).sum(2) + 1e-18
    total = b.sum(1)
    q = b / total[:, None]
    t = 10 * np.log10(total)
    c = dct(np.log(q + 1e-5), axis=1, norm="ortho")[:, 1:11]
    centroid = q @ np.log2(np.arange(450, 5000, 100))
    entropy = -(q * np.log2(q)).sum(axis=1)
    mod = np.sqrt(np.mean(np.diff(q**0.5, axis=0) ** 2, axis=1))
    return np.r_[
        c.mean(0),
        c.std(0),
        centroid.mean(),
        centroid.std(),
        centroid[-3:].mean() - centroid[:3].mean(),
        entropy.mean(),
        entropy.std(),
        mod.mean(),
        mod.std(),
        t.std(),
        t[-3:].mean() - t[:3].mean(),
    ]


def spans(y):
    db, w = detect(power(y))
    return db, [(0.016 + 0.01 * a, 0.016 + 0.01 * b, False) for a, b in w]


def inside(z, p, a, b):
    i, j = round(a * SR), min(round(b * SR), len(z))
    assert j > i >= 0
    if j - i < N:
        x = z[i:j]
        start = (N - len(x)) // 2
        return np.pad(x, (start, N - len(x) - start)), i - start
    pos = i + int((p[i + N : j + 1] - p[i : j + 1 - N]).argmax())
    return z[pos : pos + N], pos


def local(db, t, v):
    a, b, _ = v[t]
    time = np.arange(len(db)) / 100 + 0.016
    level = db[(time >= a - 1e-5) & (time < b)]
    peak = level.max()
    width = 0.01 * np.sum(level >= peak - 6.0)
    center = (a + b) / 2
    dist = min([abs(a - u) for k, (u, _, _) in enumerate(v) if k != t] + [3.0])
    lo, hi = max(0, center - 1.5), min(len(db) / 100, center + 1.5)
    covered = sum(max(0, min(w, hi) - max(u, lo)) for u, w, _ in v)
    n = sum(lo <= u < hi for u, _, _ in v)
    return np.array([b - a, width, dist, covered / (hi - lo), n]), peak


def weak(z, p, events):
    stop = min(len(z), SR * CAP)
    t = np.arange(0, stop + 1 - N, N)
    good = np.ones(len(t), dtype=bool)
    for a, b, _ in events:
        good &= ((t + N) / SR <= a - 0.03) | (t / SR >= b + 0.03)
    e = (p[t + N] - p[t]) / N
    ok = good & (e > 1e-12)
    if not np.any(ok):
        return []
    q = np.percentile(e[ok], 10)
    u = t[ok][np.argsort(abs(e[ok] - q), kind="stable")[:6]]
    return [(j / SR, (j + N) / SR, False) for j in u]


def read_audio(r):
    with sf.SoundFile(r["path"]) as f:
        x = f.read(
            frames=-1 if r["spans"] else CAP * f.samplerate,
            dtype="float32",
            always_2d=True,
        )
        y = soxr.resample(x.mean(axis=1), f.samplerate, SR)
    assert len(y) >= N and np.isfinite(y).all()
    return y


def measure(y, manual):
    scan = y[: CAP * SR]
    db, automatic = spans(scan)
    full = 10 * np.log10(np.maximum(power(y).sum(1), 1e-12)) if manual else db
    z = sosfilt(PASS, y)
    p = np.r_[0, np.cumsum(z * z)]
    quiet = weak(z, p, automatic + manual)
    noise = np.percentile(db, 12)
    out = []
    for mode, waves, levels in [(0, automatic, db), (1, manual, full), (2, quiet, db)]:
        visits = []
        for i, (a, b, strict) in enumerate(waves):
            if mode != 2:
                t, peak = local(levels, i, waves)
            else:
                t, peak = np.zeros(5), 0.0
            visits.append((i, t, peak))
        if mode == 0:
            visits = sorted(visits, key=lambda s: -s[2])[:24]
        for i, t, peak in visits:
            a, b, strict = waves[i]
            x, j = inside(z, p, a, b)
            logits = detector(scan, (a + b) / 2) if mode == 0 else [0.0, 0.0]
            dbx = 10 * np.log10(np.mean(x * x) + 1e-15)
            out.append(
                {
                    "mode": mode,
                    "time": [a, b, j / SR],
                    "strict": strict,
                    "pred": logits,
                    "timing": t,
                    "peak": peak,
                    "snr": peak - noise,
                    "level": dbx,
                    "tone": tone(x),
                    "core": embedding(x),
                }
            )
    info = {
        "sha": hashlib.sha256(scan.tobytes()).hexdigest(),
        "duration": len(y) / SR,
        "all_bursts": len(automatic),
    }
    for k in [
        "mode",
        "time",
        "strict",
        "pred",
        "timing",
        "peak",
        "snr",
        "level",
        "tone",
        "core",
    ]:
        info[k] = np.array([r[k] for r in out])
        assert np.isfinite(info[k]).all()
    return info


def process(r):
    target = path(r)
    if target.exists():
        return
    y = read_audio(r)
    v = measure(y, r["spans"])
    tmp = target.with_suffix(f".{os.getpid()}.npz")
    np.savez(tmp, **v)
    tmp.replace(target)


def main():
    assert (HERE / "LOCK.md").is_file()
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    CACHE.mkdir(parents=True, exist_ok=True)
    rows = catalog()
    todo = [r for r in rows if not path(r).exists()]
    print(len(todo), "remaining", flush=True)
    if not todo:
        return
    with (
        Run("0276 Isolated crow calls", ["encode"]).stage("encode") as st,
        ProcessPoolExecutor(8, initializer=init) as pool,
    ):
        st.update(0, len(todo))
        for i, _ in enumerate(pool.map(process, todo), 1):
            st.update(i, len(todo))
            if i % 100 == 0:
                print(i, len(todo), flush=True)


if __name__ == "__main__":
    main()
