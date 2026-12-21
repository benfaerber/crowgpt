"""Estimate an upper spacing and score separate, intermediate peaks.

A strong peak between adjacent peaks is not a physiological identification.
A single patch can even contain multiple animals.
"""

import numpy as np
from scipy.fft import rfft
from scipy.ndimage import gaussian_filter1d
from scipy.signal import resample_poly

RATE = 12000
SR = 48000
WIN = 384
STEP = 120
FFT = 1200
HZ = RATE / FFT
TAPER = np.hanning(WIN)
GRID = np.arange(470, 901, 5)
H = np.arange(1, 6)
MID = np.arange(1.5, 5, 1.0)
BINS = np.rint(GRID[:, None] * H / HZ).astype(int)
WINDOW = round(0.45 * SR)
COLUMNS = [
    "level",
    "hz",
    "regular",
    "middle",
    "support",
    "relative",
    "joint",
    "first_half",
    "second_half",
    "wobble",
]


def samples(z, freq):
    # Matrix with the frequency labels specified separately for each frame.
    j = freq / HZ
    a = np.floor(j).astype(int)
    ii = np.arange(len(z))[:, None]
    return z[ii, a] + (j - a) * (z[ii, a + 1] - z[ii, a])


def frames(x, diagnostic=False):
    assert np.ndim(x) == 1 and len(x) >= WIN * 4 and np.all(np.isfinite(x))
    y = resample_poly(np.asarray(x, dtype=float), 1, 4)
    v = np.lib.stride_tricks.sliding_window_view(y, WIN)[::STEP]
    p = abs(rfft(v * TAPER, n=FFT, axis=1)) ** 2
    energy = p[:, 45:465].sum(1) + 1e-18
    level = 10 * np.log10(energy / (FFT * (TAPER @ TAPER) * 0.5))
    narrow = gaussian_filter1d(p / energy[:, None], 2.5, axis=1, truncate=3.0)
    base = gaussian_filter1d(narrow, 12.0, axis=1, truncate=3.0)
    db = 10 * np.log10(narrow + 1e-7)
    white = db - 10 * np.log10(base + 1e-7)
    # The spacing search uses only integer harmonics. Emphasize
    # well-resolved, energetic bands. Never optimize the odd score.
    sharpness = white * np.minimum(1, np.sqrt(narrow * 5000))
    merit = np.sum(sharpness[:, BINS] * np.array([1.2, 1.25, 1.0, 0.85, 0.70]), axis=2)
    best = np.argmax(merit, axis=1)
    hz = GRID[best].astype(float)
    f = hz[:, None]
    reg = samples(db, f * H)
    center = samples(db, f * MID)
    side1 = samples(db, f * (MID - 0.25))
    side2 = samples(db, f * (MID + 0.25))
    q = 0.5 * (side1 + side2)
    # Trim extreme one-band differences to guard against silences or whistles.
    excess = np.clip(center - q, -18, 18)
    mid = np.mean(excess, axis=1)
    sup = np.mean(excess > 3, axis=1)
    main = 0.5 * (reg[:, 1:] + reg[:, :-1])
    regular = np.mean(np.clip(main - q, -18, 18), axis=1)
    relative = np.mean(np.clip(center - main, -25, 25), axis=1)
    out = {
        "level": level,
        "hz": hz,
        "regular": regular,
        "middle": mid,
        "support": sup,
        "relative": relative,
        "joint": np.minimum(mid, regular),
        "first_half": np.mean(excess[:, 0:2], axis=1),
        "second_half": np.mean(excess[:, 2:], axis=1),
        "wobble": np.mean(
            np.clip(
                samples(db, f * H - 50) + samples(db, f * H + 50) - 2 * reg, -25, 25
            ),
            axis=1,
        ),
    }
    if diagnostic:
        return out, p, db
    return out


def describe(v):
    e = v["level"]
    weight = 10 ** (np.maximum(e - e.max(), -70) / 20)
    weight /= weight.sum()
    z = {k: weight @ v[k] for k in COLUMNS}
    z["width"] = int(sum(e >= e.max() - 10)) * 10.0
    z["strong"] = weight @ ((v["middle"] > 3) & (v["regular"] > 3))
    z["peak"] = np.quantile(v["middle"][e >= e.max() - 10], 0.8)
    z["persistence"] = weight @ (v["regular"] > 3)
    # Movement of the estimated upper bands is a separate descriptive check.
    w = weight * np.maximum(v["regular"], 0) + 1e-12
    w /= w.sum()
    t = np.arange(len(e)) * STEP / RATE
    t = t - w @ t
    z["pitch"] = w @ v["hz"]
    z["sd"] = np.sqrt(w @ (v["hz"] - z["pitch"]) ** 2)
    z["trend"] = w @ (t * v["hz"]) / (w @ (t * t) + 1e-10)
    z["arch"] = np.sum(
        (w * (v["hz"] - z["pitch"])) * (1 - (t / (0.03 + np.sqrt(w @ (t * t)))) ** 2)
    )
    assert np.all(np.isfinite(list(z.values())))
    return z


def fixed(x):
    assert len(x) == WINDOW
    return describe(frames(x))


def batch(x, times):
    """Equivalent 450 ms summaries on a 100 ms grid, sharing the frame transforms."""
    start = np.rint(np.asarray(times) * SR).astype(int)
    assert (
        np.all(start % (STEP * 4) == 0)
        and min(start) >= 0
        and max(start) + WINDOW <= len(x)
    )
    n = (WINDOW // 4 - WIN) // STEP + 1
    out = []
    # Decode only a few seconds at once on long recordings.
    for j in range(0, len(start), 100):
        z = start[j : j + 100]
        a = z[0]
        f = frames(x[a : z[-1] + WINDOW])
        for i in (z - a) // (4 * STEP):
            out.append(describe({k: v[i : i + n] for k, v in f.items()}))
    return {k: np.array([r[k] for r in out]) for k in out[0]}


def stimulus(f, extra=0.0, mod=0.0, other=0.0, seed=123, noise=0.06):
    rng = np.random.default_rng(seed)
    t = np.arange(WINDOW) / SR
    phase = np.cumsum(f + mod * np.sin(2 * np.pi * 50 * t)) * 2 * np.pi / SR

    def wave(angles, keys):
        return sum(
            np.sin(a * angles + rng.uniform(0, 2 * np.pi)) / a**0.6 for a in keys
        )

    x = wave(phase, H) + extra * wave(phase, MID)
    if other:
        x += wave(np.cumsum(np.full(len(t), other)) * 2 * np.pi / SR, H)
    return (x + rng.standard_normal(len(t)) * noise).astype(np.float32)


def synthetic():
    conditions = {
        "plain": {},
        "extra": {"extra": 0.55},
        "rapid": {"mod": 45},
        "rapid_extra": {"mod": 45, "extra": 0.55},
        "noise": {"noise": 1.2},
        "mistuned": {"other": 757.0},
        "related": {"other": 311.0},
    }
    h = {}
    for key, kw in conditions.items():
        v = [
            (float(f), fixed(stimulus(f, seed=i, **kw)))
            for i, f in enumerate(np.arange(510, 861, 10))
        ]
        h[key] = {
            "n": len(v),
            "within_15": sum(abs(z["pitch"] - f) <= 15 for f, z in v),
            **{
                k: np.median([z[k] for _, z in v])
                for k in ("middle", "regular", "relative", "joint", "strong", "support")
            },
        }
    x = stimulus(635, extra=0.55, mod=25)
    assert abs(fixed(x)["middle"] - fixed(0.02 * x)["middle"]) < 0.001
    # AM and frequency modulation both create neighboring sidebands.
    z = stimulus(680) * (1 + 0.8 * np.sin(2 * np.pi * 45 * np.arange(WINDOW) / SR))
    h["am"] = {k: fixed(z)[k] for k in ("middle", "regular", "relative", "pitch")}
    return h
