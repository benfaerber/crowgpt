"""Amplitude and frequency variation in a 640 ms sound window. No fitted parameters."""

import numpy as np
import soxr
from scipy.fft import rfft
from scipy.signal.windows import tukey

SR = 48000
FS = 12000
RATE = 200
HOP = FS // RATE
FRAME = 300
FFT = 480
N = 128
WIDTH = N / RATE
BINS = np.arange(FFT // 2 + 1) * FS / FFT
F0 = np.arange(180, 601, 4)
ORDER = np.arange(2, 10)
AXIS = F0[:, None] * ORDER[None, :]
KEEP = (AXIS >= 525) & (AXIS <= 4000)


def comb():
    y = BINS[:, None, None] - AXIS[None, :, :]
    v = (np.exp(-0.5 * (y / 34) ** 2) - 0.40 * np.exp(-0.5 * (y / 85) ** 2)) * KEEP[
        None
    ]
    mat = v.sum(2)
    mat -= mat.mean(0)
    return (mat / np.linalg.norm(mat, axis=0)).astype("f")


COMB = comb()
WIN = tukey(N, 0.32).astype("f")
MOD = np.arange(1, 21)
PHI = 2 * np.pi * MOD[:, None] * np.arange(N)[None, :] / RATE
M = np.concatenate([np.cos(PHI), np.sin(PHI)], axis=0) * WIN
M -= (M.sum(1, keepdims=True) / WIN.sum()) * WIN
M = (2 * M / WIN.sum()).astype("f")


def spectrum(y):
    x = soxr.resample(y, SR, FS)
    z = np.pad(x, FRAME // 2)
    t = np.lib.stride_tricks.sliding_window_view(z, FRAME)[::HOP]
    a = abs(rfft(t * np.hanning(FRAME).astype("f"), n=FFT, axis=-1))
    a *= 2 / FRAME
    return a


def elements(y):
    a = spectrum(y)
    band = (BINS >= 500) & (BINS <= 5000)
    low = (BINS >= 500) & (BINS <= 2000)
    hi = (BINS > 2000) & (BINS <= 5000)
    part = a[:, band]
    x = a**0.65
    # Fit at each time with local shoulders as well as harmonic peaks.
    h = (x @ COMB) / (np.linalg.norm(x[:, band], axis=1, keepdims=True) + 1.0e-10)
    ix = np.argmax(h, 1)
    p = F0[ix].astype("f")
    c = h[np.arange(len(h)), ix]
    e = np.sqrt((part**2).sum(1))
    b = np.stack([np.sqrt((a[:, k] ** 2).sum(1)) for k in (low, hi)], axis=1)
    return {"bins": part, "pitch": p, "voice": c, "amp": e, "bands": b}


def modulation(x):
    # Vector valued amplitudes, possibly just a single trajectory.
    a = M @ x
    u, v = np.split(a, 2, axis=1)
    return (u * u + v * v).sum(-1)


def ratios(x, out, name):
    strength = x[:, 4:10].sum(1)
    out[name + "_power"] = np.sqrt(strength)
    out[name + "_ratio"] = strength / (x.sum(1) + 1e-9)
    out[name + "_fast"] = x[:, 10:].sum(1) / (x.sum(1) + 1e-9)
    out[name + "_peak"] = MOD[x.argmax(1)]


def measure(e, centers):
    ix = centers[:, None] - N // 2 + np.arange(N)[None, :]
    assert ix.min() >= 0 and ix.max() < len(e["amp"])
    a = e["bins"][ix]
    amp = e["amp"][ix]
    bands = e["bands"][ix]
    c = e["voice"][ix]
    p = e["pitch"][ix]
    scale = (amp**2).mean(1) ** 0.5 + 1e-8
    w = amp / (amp.mean(1, keepdims=True) + 1e-8)
    norm = amp / scale[:, None]
    out = {
        "level": 20 * np.log10(scale),
        "treble": 10
        * np.log10(
            ((bands[:, :, 1] ** 2).sum(1) + 1e-15)
            / ((bands[:, :, 0] ** 2).sum(1) + 1e-15)
        ),
        "voicing": (w * c).mean(1),
        "sustain": norm.mean(1),
        "minimum": np.percentile(norm, 15, axis=1),
        "centroid": ((a * a).sum(1) @ BINS[(BINS >= 500) & (BINS <= 5000)])
        / (N * scale * scale),
    }
    ratios(modulation(norm[:, :, None]), out, "volume")
    ratios(modulation(bands / scale[:, None, None]), out, "bands")
    ratios(modulation(a / scale[:, None, None]), out, "detail")
    # Reduce dependence of each spectral shape on gain. Gate near silence.
    shape = a / (amp[:, :, None] + 0.18 * scale[:, None, None])
    ratios(modulation(shape), out, "shape")
    for lag in [6, 14, 30]:
        out[f"change{lag}"] = np.mean(
            np.sum((shape[:, lag:] - shape[:, :-lag]) ** 2, axis=2), axis=1
        )
    out["return"] = out["change14"] - out["change30"]
    # Derive motion between adjacent pitch samples with continuous downweighting
    # of low confidence, weak or implausibly large jumps.
    weight = np.clip((c - 0.12) / 0.25, 0, 1) * np.minimum(w, 1)
    f = np.log2(p)
    pm = (f * weight).sum(1) / (weight.sum(1) + 1e-8)
    out["f0"] = 2**pm
    out["reliable"] = weight.mean(1)
    x = np.diff(f)
    w2 = np.minimum(weight[:, :-1], weight[:, 1:]) * np.exp(-0.5 * (x / 0.07) ** 2)
    dx = np.pad(x * w2, ((0, 0), (0, 1)))
    out["pitch_motion"] = abs(dx).mean(1)
    ratios(modulation(dx[:, :, None]), out, "vibrato")
    ratios(
        modulation(
            np.clip(f - pm[:, None], -0.2, 0.2)[:, :, None] * weight[:, :, None]
        ),
        out,
        "pitch",
    )
    return out


def features(e, centers):
    blocks = []
    for i in range(0, len(centers), 128):
        blocks.append(measure(e, centers[i : i + 128]))
    return {s: np.concatenate([q[s] for q in blocks]) for s in blocks[0]}


def all_scores(y, stride=10):
    e = elements(y)
    centers = np.arange(N // 2, len(e["amp"]) - N // 2, stride)
    return {"time": centers / RATE} | features(e, centers)
