"""Mix in local noise without changing which caller produced the source."""

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0183-hard-exchanges"))
from exchange import ROWS, F, marked, save
from voice import patches


def peak(y):
    return np.max(uniform_filter1d(F.power(y).sum(1).astype(float), 5))


def spectrum(y):
    return patches(y, [(0, 25)])["spectrum"]


def record(r):
    y = F.load(ROWS[r["rid"]])
    clips = [y[t * 160 : t * 160 + 4000] for t in r["a"][-2:] + [r["b"]]]
    if min(map(len, clips)) < 4000:
        return None
    a, b, c = clips
    pa, pb, pc = map(peak, clips)
    m = spectrum(b)

    def dist(x):
        return float(np.linalg.norm(spectrum(x) - m))

    blocks = np.lib.stride_tricks.sliding_window_view(y, 4000)[::800]
    order = np.argsort((blocks**2).mean(1))
    out = {
        "date": r["date"],
        "rise": 10 * np.log10(pc / pb),
        "real": dist(c),
        "original": dist(a),
    }
    for q, name in [(0, "low"), (0.2, "higher")]:
        noise = blocks[order[int(q * len(order))]]
        if q == 0:
            out["snr"] = 10 * np.log10(pc / peak(noise))
        # Keep ambient noise at its original level when simulating a distant call.
        target = min(pc, pa)
        mix = a * np.sqrt(target / pa) + noise * np.sqrt(1 - target / pa)
        mix = mix * np.sqrt(pc / peak(mix))
        out[name] = dist(mix)
    return out


def summarize(rows):
    d, idx = np.unique([r["date"] for r in rows], return_inverse=True)
    w = np.random.default_rng(192).exponential(size=(5000, len(d)))[:, idx]
    a = np.array([r["real"] for r in rows])
    out = {"n": len(a), "dates": len(d), "real": np.median(a)}
    for key in ["original", "low", "higher"]:
        b = np.array([r[key] for r in rows])
        gain = a - b
        out[key] = {
            "mock": np.median(b),
            "wins": int((a > b).sum()),
            "mean_gap": [
                gain.mean(),
                *np.quantile(w @ gain / w.sum(1), [0.025, 0.975]),
            ],
        }
    return out


if __name__ == "__main__":
    data = []
    for r in marked():
        if (
            "b" not in r
            or r["gap"] <= 6
            or len(r["a"]) < 2
            or min(np.diff(r["a"][-2:] + [r["b"]])) < 25
        ):
            continue
        x = record(r)
        if x:
            data.append(x)
    out = {
        k: summarize(g)
        for k, g in [
            ("all", data),
            ("louder", [r for r in data if r["rise"] > 0]),
            ("quieter", [r for r in data if r["rise"] <= 0]),
            ("clear", [r for r in data if r["snr"] >= 15]),
        ]
        if g
    }
    save(HERE / "results.json", out)
    for k, v in out.items():
        print(k, v["n"], v["real"], v["low"], v["higher"]["wins"])
