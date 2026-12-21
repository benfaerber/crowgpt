"""Short, fixed waveform slices at each detected pulse. No following gap."""

import sys
from pathlib import Path

import numpy as np
from scipy.fft import rfft
from scipy.signal import sosfilt
from scipy.signal.windows import tukey

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0224-fast-and-slow"))
from trains import hooded, labeled, novel, sound

# isort: split
from fast import MID
from paired import save, stats
from pulse import HP, SR
from transfer import click

HALF = 23 * 16
TAPER = tukey(2 * HALF, 0.35)
HZ = np.arange(513) * SR / 1024


__all__ = [
    "click",
    "data",
    "db",
    "describe",
    "extract",
    "features",
    "labeled",
    "main",
    "novel",
    "physical",
    "save",
    "segments",
    "slices",
]


def db(a):
    return 10 * np.log10(np.maximum(a, 1.0e-18))


def slices(y, centers):
    k = centers[:, None] + np.arange(-HALF, HALF)
    return y[k] if k.min() >= 0 and k.max() < len(y) else None


def physical(y, centers):
    raw = slices(y, centers)
    if raw is None:
        return None, None
    out = {}
    for name, filt in [("wide", HP), ("mid", MID)]:
        z = slices(sosfilt(filt, y), centers)
        energy = (z * TAPER) ** 2
        power = np.sum(energy, 1)
        dist = np.cumsum(energy, axis=1) / (power[:, None] + 1.0e-18)
        u, v, w = [(np.argmax(dist >= p, axis=1) - HALF) / 16 for p in (0.1, 0.5, 0.9)]
        out[name + "_db"] = db(power)
        out[name + "_width"] = w - u
        out[name + "_offset"] = v
        out[name + "_skew"] = w - 2 * v + u
        out[name + "_tail"] = db(energy[:, HALF + 128 :].mean(1)) - db(
            energy[:, HALF - 128 : HALF + 128].mean(1)
        )
    p = abs(rfft(raw * TAPER, n=1024, axis=1)) ** 2

    def part(a, b):
        return (HZ >= a) & (HZ < b)

    def band(a, b):
        return p[:, part(a, b)].sum(1)

    active = part(1000, 6700)
    freq = HZ[active]
    dist = p[:, active] / (band(1000, 6700)[:, None] + 1.0e-18)
    out["centroid"] = dist @ freq
    out["spread"] = np.sqrt(np.maximum(0.0, dist @ (freq**2) - out["centroid"] ** 2))
    out["entropy"] = -np.sum(dist * np.log(dist + 1.0e-15), 1)
    out["low_shape"] = db(band(650, 1200)) - db(band(1200, 2600))
    out["top_shape"] = db(band(3400, 6600)) - db(band(1200, 2600))
    out["upper_mid"] = db(band(2100, 3200)) - db(band(1200, 2100))
    out["dominant"] = HZ[part(1200, 3000)][np.argmax(p[:, part(1200, 3000)], axis=1)]
    out["gap"] = np.r_[np.nan, np.diff(centers) / 16]
    return out, np.sqrt(dist)


def features(y, centers):
    data, spec = physical(y, centers)
    if data is None:
        return None
    # At least four preceding peaks, hence three previous gaps.
    x = {
        k: v[4:] - np.mean([v[4 - j : -j] for j in (1, 2, 3)], axis=0)
        for k, v in data.items()
    }
    x["gap_change"] = data["gap"][4:] - data["gap"][3:-1]
    x["mismatch"] = 1 - np.mean(
        [np.sum(spec[4:] * spec[4 - j : -j], axis=1) for j in (1, 2, 3)], axis=0
    )
    assert all(np.isfinite(v).all() for v in x.values())
    return x


def segments(r):
    c = np.array(r["train"]["pulses"]) * 32
    y = sound(r)
    i = max(0, c[0] - 4800)
    return y[i : c[-1] + 4800], c - i


def extract(r):
    y, t = segments(r)
    z = features(y, t)
    if z is None:
        return
    return {"id": r["id"], "group": r["group"], "x": z}


def data(g):
    return [u for r in g if (u := extract(r)) is not None]


def describe(g):
    out = {}
    for k in g[0]["x"]:
        out[k] = stats([(r["group"], r["x"][k][-1], r["x"][k][-2]) for r in g])
    return out


def main():
    g = data(hooded(0))
    print(len(g))
    for k, v in describe(g).items():
        print(k, v["positive"], np.round(v["mean"], 2), np.round(v["difference"], 2))


if __name__ == "__main__":
    main()
