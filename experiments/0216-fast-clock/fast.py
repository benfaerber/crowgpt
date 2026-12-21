"""Test pulse-to-pulse temporal drift at the scale of a rattle."""

import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0215-finding-the-suffix"))
from paired import primary, save, stats
from pulse import HP, SR, F, candidates, pulse_envelope

OUT = F.DATA / "experiments" / HERE.name
MID = butter(3, [1100, 2600], btype="bandpass", fs=SR, output="sos")


def delta(t):
    d = np.diff(t)[1:-1]
    return float(d[:3].mean()), float(d[-3:].mean())


def metrics(times):
    d = np.diff(times)
    first, last = delta(times)
    return {
        "first": first,
        "last": last,
        "all_first": float(d[:3].mean()),
        "all_last": float(d[-3:].mean()),
        "slope": float(np.polyfit(np.arange(len(d) - 2), d[1:-1], 1)[0]),
        "penultimate": float(d[-2]),
        "final": float(d[-1]),
        "first_interval": float(d[0]),
        "mean": float(d.mean()),
        "inner_count": len(d) - 2,
        "intervals": d.tolist(),
    }


def energy_center(y, ticks, filt):
    v = sosfiltfilt(filt, y) ** 2
    centers = []
    dur = []
    for at in ticks * 32:
        offset = np.arange(-368, 369)
        if at + offset[0] < 0 or at + offset[-1] >= len(v):
            return None, None
        w = v[at + offset]
        c = np.cumsum(w) / (w.sum() + 1e-18)
        centers.append((at + offset[np.searchsorted(c, 0.5)]) / 16)
        dur.append((np.searchsorted(c, 0.9) - np.searchsorted(c, 0.1)) / 16)
    return np.array(centers), np.array(dur)


def fake(y, peaks):
    center = peaks[len(peaks) // 2] * 32
    template = y[center - 368 : center + 368].copy()
    template *= np.minimum(1, np.hanning(len(template)) * 6)
    env = pulse_envelope(y)
    gain = 10 ** ((env[peaks] - env[peaks[len(peaks) // 2]]) / 20)
    times = 1600 + np.arange(len(peaks)) * 1056
    z = np.zeros(int(times[-1] + 1600))
    for t, g in zip(times, gain):
        z[t - 368 : t + 368] = template * g
    found = list(candidates(pulse_envelope(z)))
    return max(found, key=lambda r: r["n"]) if found else None


def reverse(y, peaks):
    selected = ((len(y) - 1) / 32 - peaks)[::-1]
    choices = list(candidates(pulse_envelope(y[::-1])))
    chosen = [
        g
        for g in choices
        if g["n"] == len(peaks)
        and abs(selected[0] - g["pulses"][0]) <= 6
        and abs(selected[-1] - g["pulses"][-1]) <= 6
    ]
    return chosen[0] if chosen else None


def measure(r, row):
    q = r["train"]
    ticks = np.array(q["pulses"])
    y = F.load(row)
    a = max(0, int(ticks[0]) - 180)
    v = y[a * 32 : (ticks[-1] + 180) * 32]
    t = ticks - a
    out = {k: r[k] for k in ["id", "date", "lc", "mave", "coo", "half"]}
    out["peak"] = metrics(2 * t)
    out["n"] = q["n"]
    for name, filt in [("band", HP), ("mid", MID)]:
        c, dur = energy_center(v, t, filt)
        if c is None:
            continue
        out[name] = metrics(c)
        out[name]["width"] = [dur[:3].mean(), dur[-3:].mean()]
    for key, g in [("fake", fake(v, t)), ("reverse", reverse(v, t))]:
        if g and g["n"] == len(t):
            out[key] = metrics(2 * np.array(g["pulses"]))
    return out


def aggregate(data, k="peak"):
    g = [(r["date"], r[k]) for r in data if k in r]
    if not g:
        return {}
    out = {}
    for key, a, b in [
        ("primary", "last", "first"),
        ("edges", "all_last", "all_first"),
        ("terminal", "final", "penultimate"),
    ]:
        out[key] = stats([(day, m[a], m[b]) for day, m in g])
    out["slope"] = stats([(day, m["slope"], 0) for day, m in g])
    if k in ["mid", "band"]:
        out["width"] = stats([(d, m["width"][1], m["width"][0]) for d, m in g])
    return out


def main():
    src = {r["id"]: r for r in F.corpus()}
    OUT.mkdir(exist_ok=True, parents=True)
    out = {}
    for h in [0, 1]:
        g = [r for r in primary(h) if r["train"] and r["train"]["n"] >= 10]
        tests = [measure(r, src[r["id"]]) for r in g]
        save(OUT / f"part{h}.json", tests)
        variants = {
            "lc": [r for r in tests if r["lc"]],
            "mave": [r for r in tests if r["mave"]],
            "other": [r for r in tests if not r["lc"]],
            "coo": [r for r in tests if r["coo"]],
            "unmarked": [r for r in tests if not r["coo"]],
        }
        variants.update(
            {
                y: [r for r in tests if r["date"].startswith(y)]
                for y in sorted({v["date"][:4] for v in tests})
            }
        )
        variants["weak"] = [
            r | {"peak": metrics(np.array(r["train"]["pulses"]) * 2)}
            for r in primary(h, True)
            if r["train"] and r["train"]["n"] >= 8
        ]
        res = out[str(h)] = {
            k: aggregate(tests, k) for k in ["peak", "band", "mid", "fake", "reverse"]
        }
        res["subsets"] = {k: aggregate(x) for k, x in variants.items()}
        for name, v in list(res.items())[:5] + list(res["subsets"].items()):
            if not v:
                continue
            z = v["primary"]
            print(
                h,
                name,
                z["n"],
                z["days"],
                z["positive"],
                np.round(z["mean"], 2),
                np.round(z["difference"], 2),
                z["tail"],
            )
    save(HERE / "results.json", out)
