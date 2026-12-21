"""Aligned local measurements at camera landmarks and time-matched controls."""

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_closing, binary_opening

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0250-at-bill-contact"))
sys.path.insert(0, str(HERE.parent / "0254-between-harmonics"))
from contrast import Run, by, inside, paired_stats, sounds
from spectrum import RATE, STEP, WIN, frames

# isort: split
from marked import DATA, save

OUT = DATA / "experiments" / HERE.name
FIELDS = [
    "strong",
    "level",
    "middle",
    "regular",
    "fraction",
    "mix",
    "pitch_power",
    "reviewed",
    "any_crow",
    "loud",
    "active_strong",
    "wobble",
    "high",
    "low",
]
__all__ = [
    "FIELDS",
    "HERE",
    "OUT",
    "Run",
    "annotations",
    "by",
    "controls",
    "events",
    "paired_stats",
    "save",
    "summaries",
]


def measure(wave):
    parts = []
    n = (len(wave) // 4 - WIN) // STEP + 1
    for i in range(0, n, 900):
        a = max(0, i - 2)
        b = min(n, i + 902)
        z = frames(wave[a * STEP * 4 : ((b - 1) * STEP + WIN) * 4])
        parts.append({k: x[i - a : min(i + 900, n) - a] for k, x in z.items()})
    s = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    assert all(len(v) == n for v in s.values())
    s["time"] = (np.arange(n) * STEP + WIN / 2) / RATE
    return s


def profile(r, k):
    path = OUT / f"set{k}-{r['no']:03}.npz"
    if not path.exists():
        z = measure(r["wave"])
        tmp = path.with_suffix(".new.npz")
        np.savez(tmp, **z)
        tmp.replace(path)
    z = dict(np.load(path))
    t = z.pop("time") + r["dt"]
    f = r["measure"]
    for key in (
        "pitch_power",
        "reviewed",
        "any_crow",
        "return",
        "pitch_ratio",
        "bands_ratio",
    ):
        z[key] = np.interp(t, r["clock"], f[key])
    z["mix"] = z["return"] + z["pitch_ratio"] + z["bands_ratio"]
    z["strong"] = ((z["regular"] > 3) & (z["middle"] > 3)).astype(float)
    floor = np.percentile(z["level"], 10)
    z["loud"] = (z["level"] >= floor + 6).astype(float)
    z["active_strong"] = z["strong"] * z["loud"]
    z["fraction"] = z["strong"]
    z["high"] = z["second_half"]
    z["low"] = z["first_half"]
    burst = binary_opening(binary_closing(z["loud"] == 1, np.ones(7)), np.ones(10))
    ends = t[:-1][burst[:-1] & ~burst[1:]] + 0.005
    return r | {"z": z, "time": t, "floor": floor, "ends": ends, "deck": k}


def annotations():
    OUT.mkdir(exist_ok=True, parents=True)
    rows = [(r, k) for k in (1, 2) for r in sounds(k)]
    out = []
    with Run("0253 Spectra during contact", ["measure"]).stage("measure") as stage:
        for i, (r, k) in enumerate(rows, 1):
            out.append(profile(r, k))
            stage.update(i, len(rows))
    return out


def summaries(r, t, left, right, fields=FIELDS):
    i, j = np.searchsorted(r["time"], [t + left - 1e-8, t + right - 1e-8])
    if j - i < round((right - left) * 100) - 1:
        return None
    z = r["z"]
    s = slice(i, j)
    level = z["level"][s]
    w = 10 ** (np.maximum(level - level.max(), -70) / 20)
    w /= w.sum()
    a = []
    for k in fields:
        if k == "level":
            a.append(10 * np.log10(np.mean(10 ** (level / 10))))
        elif k in (
            "fraction",
            "loud",
            "active_strong",
            "mix",
            "pitch_power",
            "reviewed",
            "any_crow",
        ):
            a.append(np.mean(z[k][s]))
        else:
            a.append(w @ z[k][s])
    return np.array(a)


def point(r, t, extent=0.35, hole=0.05, require=True):
    interval = [(t - a, b - t) for a, b in r["active"] if a - 1e-6 <= t <= b + 1e-6]
    start, end = interval[0] if interval else (-1.0, -1.0)
    if require and min(start, end) < extent - 1e-7:
        return
    pre = summaries(r, t, -extent, -hole)
    post = summaries(r, t, hole, extent)
    if pre is None or post is None:
        return
    d = r["ends"] - t
    offset = np.clip(d[np.argmin(abs(d))], -1, 1) if len(d) else 2.0
    return {
        "uploader": r["uploader"],
        "deck": r["deck"],
        "no": r["no"],
        "key": r["key"],
        "t": t,
        "pre": pre,
        "post": post,
        "change": post - pre,
        "level": pre[1],
        "strong": pre[0],
        "end": end,
        "start": start,
        "offset": offset,
        "after": post[1],
        "regular": pre[3],
        "snr": pre[1] - r["floor"],
        "clean": bool(
            abs(r["duration_error"]) <= 0.25
            and abs(r["dt"]) <= 0.1
            and not r["has_slow"]
        ),
    }


def controls(g, extent=0.35, hole=0.05, guard=None, ending=False):
    margin = extent if guard is None else guard
    rows = []
    for r in g:
        t = (
            np.array([b for _, b in r["active"]])
            if ending
            else np.arange(0, r["time"][-1], 0.05)
        )
        mask = ~inside(t, [(u["on"], u["off"]) for u in r["touch"]], -margin)
        mask &= inside(t, r["active"], 0 if ending else extent)
        for s in t[mask]:
            d = point(r, s, extent, hole, require=not ending)
            if d and (not ending or d["start"] >= extent - 1e-8):
                rows.append(d)
    return rows


def events(g, anchor="on", extent=0.35, hole=0.05, shift=0.0, require=True, grade="I"):
    rows = []
    for r in g:
        for v in r["touch"]:
            if v["grade"] != grade:
                continue
            a = point(r, v[anchor] + shift, extent, hole, require)
            if a is None:
                continue
            recent = any(
                u["off"] >= v["on"] - 0.75 and u["on"] < v["on"] and u is not v
                for u in r["touch"]
            )
            rows.append(
                a | {"prior": recent, "item": v["item"], "length": v["off"] - v["on"]}
            )
    return rows
