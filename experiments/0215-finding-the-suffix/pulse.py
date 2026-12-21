"""Fast acoustic measurements of isolated pulses and short tonal sweeps."""

import sys
from pathlib import Path

import numpy as np
from scipy.fft import rfft
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, find_peaks, sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0213-rattle-transfer"))
from rattle import F, labels, save

OUT = F.DATA / "experiments" / HERE.name
SR = 16000
HP = butter(3, [1400, 6800], btype="bandpass", fs=SR, output="sos")
WINDOW = np.hanning(320)


__all__ = [
    "analyze",
    "candidates",
    "curve",
    "db",
    "labels",
    "powers",
    "pulse_envelope",
    "save",
    "sweep",
]


def db(x):
    return 10 * np.log10(np.maximum(x, 1e-14))


def pulse_envelope(y):
    # One value every 2 ms.
    z = sosfilt(HP, y)
    energy = np.mean(z[: len(z) // 32 * 32].reshape(-1, 32) ** 2, 1)
    return db(uniform_filter1d(energy, 5))


def candidates(env):
    top = maximum_filter1d(env, 401)
    peaks, d = find_peaks(env, distance=18, prominence=5, height=top - 18)
    if len(peaks) < 6:
        return
    ranges = np.flatnonzero((np.diff(peaks) < 20) | (np.diff(peaks) > 50)) + 1
    for ix in np.split(np.arange(len(peaks)), ranges):
        if len(ix) < 6:
            continue
        t = peaks[ix]
        gap = np.diff(t)
        med = np.median(gap)
        d["prominences"][ix]
        # Break outliers at either end rather than absorb a trailing click.
        boundaries = np.flatnonzero(abs(gap - med) > 0.25 * med) + 1
        for sub in np.split(ix, boundaries):
            if len(sub) < 6:
                continue
            u = peaks[sub]
            dist = np.diff(u)
            cv = float(dist.std() / dist.mean())
            prominence = float(np.median(d["prominences"][sub]))
            variation = float(np.std(env[u]))
            if cv > 0.1 or prominence < 8 or variation > 7:
                continue
            score = prominence - 40 * cv - variation + min(20, len(u)) * 0.65
            yield {
                "pulses": u.tolist(),
                "n": len(u),
                "rate_ms": float(dist.mean() * 2),
                "cv": cv,
                "prominence": prominence,
                "level": float(np.median(env[u])),
                "strength": score,
            }


def powers(y, t):
    # 20 ms Hann window, 2 ms hop, 50 Hz per FFT bin.
    q = (16 * 2 * t).astype(int)
    j = q[:, None] + np.arange(-160, 160)
    z = y[np.clip(j, 0, len(y) - 1)]
    return db(abs(rfft(z * WINDOW, axis=1)[:, :33]) ** 2)


def sweep(y, first, last, side):
    # Use identical windows before and after. Times here and below are in 2 ms ticks.
    indices = np.arange(11, 86)
    t = first - 96 + indices if side == "before" else last + indices
    if t[0] < 5 or 32 * t[-1] + 160 > len(y):
        return
    p = powers(y, t)
    return curve(p)


def curve(p):
    # 0–80 ms relative contour, estimate small variations in frequency and onset.
    bins = np.array([13, 11, 10, 10, 10, 10, 10, 10, 9, 9, 8])
    idx = np.arange(11) * 4
    bands = np.arange(6, 29)
    reference = np.median(p[:, bands], axis=1)
    out = {}
    for key, path in [
        ("fall", bins),
        ("rise", bins[::-1]),
        ("steady", np.full(11, 10)),
    ]:
        vals = []
        for df in [-1, 0, 1]:
            band = path + df
            v = p[np.arange(35)[:, None] + idx, band]
            contrast = v - reference[np.arange(35)[:, None] + idx]
            fit = v - np.median(p[:, band], axis=0)
            # Average tonal concentration and local change.
            val = np.mean(0.7 * contrast + 0.3 * fit, axis=1)
            j = val.argmax()
            vals.append((float(val[j]), int(j + 11), df))
        score, pos, shift = max(vals)
        out[key] = score
        if key == "fall":
            out.update(at=pos, hz=500 + 50 * shift)
    return out


def analyze(y):
    if len(y) < SR * 0.3:
        return []
    env = pulse_envelope(y)
    g = sorted(candidates(env), key=lambda z: -z["strength"])
    for r in g:
        first, last = r["pulses"][0], r["pulses"][-1]
        r.update(first=first, last=last)
        for side in ["after", "before"]:
            r[side] = sweep(y, first, last, side)
        r["inside"] = sweep(y, first, r["pulses"][-5], "after")
    return g
