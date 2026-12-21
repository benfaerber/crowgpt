"""Pulse times from the new blind intervals. No minimum regularity score."""

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0248-blind-rattle-search"))
from cards import F, audio, catalog, rows
from overlap import check
from pulses import FS, HOP, RATE, envelope
from review import joined, save

OUT = F.DATA / "experiments" / HERE.name


def period(x):
    """Shared modulation, either band alone cannot suffice."""
    low = max(7, 4 * RATE / x.shape[1])
    if low > 36:
        return
    # Dense fixed grid independent of the number of pulses.
    y = x - x.mean(1, keepdims=True)
    m = np.fft.rfft(y, n=RATE * 8, axis=1)
    a = np.arange(int(np.ceil(low * 8)), 36 * 8 + 1)
    v = (m[0, a] * m[1, a].conj()).real
    j = a[np.argmax(v)]
    if max(v) <= 0:
        return
    return 8000 / j


def times(x, pre, post, p, band=None, prominence=0.18):
    y = x.mean(0) if band is None else x[band]
    y = gaussian_filter1d(y, 1.25) - gaussian_filter1d(y, 25)
    ix, props = find_peaks(y, distance=10, prominence=prominence)
    keep = (ix >= pre) & (ix < post)
    ix = ix[keep]
    if not len(ix):
        return []
    heights = props["prominences"][keep]
    gap = np.diff(ix) * 1000 / RATE
    breaks = np.flatnonzero((gap < 0.55 * p) | (gap > 1.50 * p)) + 1
    chunks = np.split(np.arange(len(ix)), breaks)
    pos = max(chunks, key=lambda t: (len(t), heights[t].mean()))
    t = ix[pos]
    # Local quadratic interpolation.
    off = 0.5 * (y[t - 1] - y[t + 1]) / (y[t - 1] - 2 * y[t] + y[t + 1] + 1e-14)
    return (t + np.clip(off, -0.5, 0.5)) * 1000 / RATE


def measure(env, reference, a, b, back=None):
    # a, b in seconds, relative to the start of this buffer.
    i, j = round(a * RATE), round(b * RATE)
    p = period(env[:, i:j])
    if p is None:
        return {"period": None}
    start, end = max(0, i - 25), min(env.shape[1], j + 25)
    z = {"period": p}
    for name, band, threshold in [
        ("main", None, 0.18),
        ("lo", 0, 0.18),
        ("hi", 1, 0.18),
        ("weak", None, 0.10),
        ("strong", None, 0.30),
    ]:
        t = times(env, start, end, p, band, threshold)
        z[name] = np.asarray(t) / 1000 + reference
    if back is not None:
        n = env.shape[1]
        q = period(back[:, n - j : n - i])
        if q is not None:
            z["reverse"] = np.asarray(times(back, n - end, n - start, q)) / 1000
    return z


def read(r, src):
    wave = audio(src[r["id"]])
    # Include audio beyond the card for filtering only.
    i = max(0, round(r["a"] * FS) - FS // 2)
    j = min(len(wave), round(r["b"] * FS) + FS // 2)
    j -= (j - i) % HOP
    x = wave[i:j]
    ref = i / FS
    z = measure(
        envelope(x), ref, r["a"] - ref, min(r["b"], j / FS) - ref, envelope(x[::-1])
    )
    return r | {"timing": z}


def extract():
    prior = {r["id"]: r for r in rows()}
    _, links = check()
    linked = {v[k] for v in links for k in ["a", "b"]}
    src = {r["id"]: r for r in catalog()}
    fresh = []
    duplicate = []
    old = []
    for r in joined():
        if r["mark"] != "R" or r["id"] in linked:
            continue
        if r["kind"] == "peak":
            fresh.append(r)
        if r["kind"] == "comparison":
            duplicate.append(r)
        if r["kind"] == "old" and r["prior"] == "R" and r["disjoint"]:
            t = prior[r["id"]]["train"]
            old.append(r)
            old.append(
                r
                | {
                    "kind": "first",
                    "a": t["first"] * 0.002 - 0.02,
                    "b": t["last"] * 0.002 + 0.02,
                }
            )
    assert len(fresh) == 77
    out = []
    tasks = fresh + duplicate + old
    with F.Run("0249 pulse times", ["read"]).stage("read") as stage:
        for i, r in enumerate(tasks, 1):
            out.append(read(r, src))
            if i % 10 == 0 or i == len(tasks):
                stage.update(i, len(tasks))
    OUT.mkdir(exist_ok=True, parents=True)
    save(OUT / "measured.json", out)


if __name__ == "__main__":
    extract()
