"""Direction-neutral estimation of low, sustained frequency tracks."""

import sys
from pathlib import Path

import numpy as np
from scipy.fft import rfft
from scipy.signal import butter, find_peaks, sosfiltfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0224-fast-and-slow"))
from trains import F, hooded, labeled, novel, sound

# isort: split
from paired import save, stats, tone
from pulse import pulse_envelope
from transfer import click

OUT = F.DATA / "experiments" / HERE.name
LOW = butter(3, [250, 1200], fs=16000, btype="bandpass", output="sos")
HANN = np.hanning(384)
FREQ = 16000 / 2048


__all__ = [
    "assess",
    "choose",
    "labeled",
    "novel",
    "periodicity",
    "pilot",
    "save",
    "stats",
    "trace",
    "track",
]


def periodicity(y, center):
    x = y[center - 192 : center + 192].astype("d")
    x = x - x.mean()
    if len(x) != 384:
        return 0.0, 0.0
    v = np.correlate(x, x, mode="full")[383:444] / (np.sum(x * x) + 1.0e-15)
    peaks, _ = find_peaks(v)
    possible = [k for k in peaks if 13 <= k <= 58 and v[k] >= 0.30]
    if not possible:
        return 0.0, 0.0
    k = possible[0]
    shift = 0.5 * (v[k - 1] - v[k + 1]) / (v[k - 1] - 2 * v[k] + v[k + 1])
    return float(16000 / (k + shift)), float(v[k])


def trace(y, t):
    i = t[:, None] + np.arange(-192, 192)
    p = abs(rfft(y[i] * HANN, n=2048, axis=1)[:, 36:148]) ** 2
    c = 10 * np.log10((p.max(1) + 1.0e-14) / (np.median(p, 1) + 1.0e-14))
    f = (p.argmax(1) + 36) * FREQ
    return c, f


def choose(c, f):
    keep = np.flatnonzero((c >= 8) & (f >= 300) & (f <= 1120))
    if not len(keep):
        return
    gap = np.diff(keep)
    breaks = np.flatnonzero((gap > 2) | (abs(np.diff(f[keep])) > 100 * gap)) + 1
    modes = []
    for ix in np.split(keep, breaks):
        span = ix[-1] - ix[0] + 1
        if span < 14 or len(ix) < 0.8 * span or np.median(c[ix]) < 11:
            continue
        modes.append((float(np.sum(c[ix] - 6)), ix))
    if modes:
        return max(modes, key=lambda pair: pair[0])[1]


def track(y, low, ref, side, stop=180):
    ms = np.arange(20, stop + 1, 4)
    if side < 0:
        ms = -ms[::-1]
    t = ref + ms * 16
    if t[0] < 192 or t[-1] + 192 > len(y):
        return
    c, f = trace(y, t)
    ix = choose(c, f)
    if ix is None:
        return {}
    a, b = ix[:3], ix[-3:]
    f1 = float(np.median(f[a]))
    f2 = float(np.median(f[b]))
    start = int(ms[ix[0]])
    end = int(ms[ix[-1]])
    line = {
        "start": start,
        "end": end,
        "hz1": f1,
        "hz2": f2,
        "delta": f1 - f2,
        "level": float(np.median(c[ix])),
        "duration": end - start,
        "fall": f1 - f2 >= 70.0,
        "rise": f2 - f1 >= 70.0,
    }
    p = np.array([periodicity(low, k) for k in t[ix]])
    valid = p[:, 0] > 0
    if valid[:3].sum() >= 2 and valid[-3:].sum() >= 2:
        a, b = [float(np.median(q[q > 0])) for q in (p[:3, 0], p[-3:, 0])]
        line.update(
            ac1=a,
            ac2=b,
            check=bool(a - b >= 70.0),
            reliable=float(valid.mean()),
            agreement=float(np.mean(abs(f[ix] - p[:, 0]) <= 50.0)),
        )
    return line


def assess(r):
    y = sound(r)
    t = r["train"]
    p = t["first"] * 32
    q = t["last"] * 32
    a = max(0, p - 8000)
    b = q + 8000
    z = y[a:b].astype("d")
    lo = sosfiltfilt(LOW, z)
    env = pulse_envelope(z)
    row = {k: v for k, v in r.items() if k not in ("train", "id", "time")}
    row["reference"] = tone(t["after"])
    row["level"] = t["level"]
    row["click_eligible"] = p >= 5600 and len(y) - q >= 5600
    for name, ref, sign in [("after", q - a, 1), ("before", p - a, -1)]:
        pos = {
            "first": p // 32 - a // 32,
            "last": q // 32 - a // 32,
            "level": t["level"],
        }
        t0 = track(z, lo, ref, sign)
        row[name] = t0
        row[name + "_long"] = track(z, lo, ref, sign, 300)
        row[name + "_click"] = click.clicks(env, pos, sign)
        row[name + "_reversed"] = track(z[::-1], lo[::-1], len(z) - ref, -sign)
        if t0:
            assert t0["delta"] == -row[name + "_reversed"]["delta"]
    return row


def pilot():
    g = [assess(r) for r in hooded(0, 8)]
    for r in g:
        k = r["after"]
        print(
            "M" if r["mave"] else "L",
            int(r["reference"]),
            [
                (r[key] or {}).get("fall", 0)
                for key in ["after", "after_long", "before"]
            ],
            [round(k.get(i, 0)) for i in ["start", "end", "hz1", "hz2", "ac1", "ac2"]]
            if k
            else "-",
        )


if __name__ == "__main__":
    pilot()
