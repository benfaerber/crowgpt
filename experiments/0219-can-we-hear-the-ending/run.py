"""Same acoustic tail, new background. No refitting on the test recordings."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt
from scipy.signal.windows import tukey

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0218-acoustic-search"))
from transfer import OUT as CACHE
from transfer import F, files, readwindow, save, select, sf, stats, tone

# isort: split
from paired import primary
from pulse import SR, powers, sweep

OUT = CACHE.parent / HERE.name


def american():
    d = json.loads((CACHE / "events.json").read_text())
    g, _ = select(d)
    src = files()
    for r, z in g:
        if not z:
            continue
        t = z["train"]
        if not t["before"] or not t["after"]:
            continue
        with sf.SoundFile(src[r["id"]]["path"]) as f:
            y, _start = readwindow(f, z["time"])
        yield r["who"], y, t


def hooded(half):
    src = {r["id"]: r for r in F.corpus()}
    for r in primary(half):
        t = r["train"]
        if not t:
            continue
        if half == 0 and not (r["coo"] and tone(t["after"])):
            continue
        if half == 1 and not (t["before"] and t["after"]):
            continue
        yield r["date"], F.load(src[r["id"]]), t


def inject(trials):
    bp = butter(5, [250, 1100], btype="bandpass", fs=SR, output="sos")
    inputs = []
    for d, y, t in hooded(0):
        sl = slice(32 * (t["last"] + 6), 32 * (t["last"] + 82))
        z = sosfiltfilt(bp, y)[sl]
        z *= tukey(len(z), alpha=0.15)
        inputs.append((z, t["level"]))
    out = {}
    for gain in [None, 6, 0, -6, -12]:
        hits = []
        for _, y, t in trials:
            a = 32 * (t["last"] + 6)
            row = []
            for z, level in inputs:
                v = np.zeros_like(y) if gain is None else y.copy()
                v[a : a + len(z)] += z * 10 ** ((t["level"] - level + (gain or 0)) / 20)
                row.append(tone(sweep(v, t["first"], t["last"], "after")))
            hits.append(row)
        h = np.array(hits)
        out["alone" if gain is None else str(gain)] = {
            "n": int(h.size),
            "hits": int(h.sum()),
            "rate": h.mean(),
            "recipients": len(h),
            "donors": len(inputs),
            "at_least_half": int(sum(h.mean(1) >= 0.5)),
            "donor_range": np.percentile(h.mean(0), [0, 50, 100]).tolist(),
        }
    return out


def expanded(y, first, last):
    idx = np.arange(11, 86)
    front = first - 96 + idx
    tail = last + idx
    if front[0] < 5 or 32 * tail[-1] + 160 > len(y):
        return

    def score(i):
        p = powers(y, i)
        reference = np.median(p[:, 6:29], axis=1)
        dt = np.arange(35)[:, None] + np.arange(11) * 4
        path = np.array([13, 11, 10, 10, 10, 10, 10, 10, 9, 9, 8])
        shift = np.arange(-3, 10)[:, None, None]

        def val(bins):
            band = shift + bins
            v = p[dt, band]
            focus = p[:, band]
            return (
                (0.7 * (v - reference[dt]) + 0.3 * (v - np.median(focus, axis=0)))
                .mean(-1)
                .max()
            )

        return val(path), val(path[::-1])

    return score(tail), score(front)


def compare(trials):
    items = []
    for d, y, t in trials:
        g = []
        for i in range(5):
            dist = round(i * t["rate_ms"] / 2)
            q = expanded(y, t["first"] - dist, t["last"] + dist)
            if q:
                g.append(q)
        if not g:
            continue
        items.append((d, np.array(g)))
    out = {}
    for key in ["pitch", "also_lag"]:
        candidate = [
            (d, v[0] if key == "pitch" else v.max(0))
            for d, v in items
            if key == "pitch" or len(v) == 5
        ]

        def binary(z):
            return bool(z[0] >= 9 and z[0] >= z[1] + 1)

        out[key] = {
            "score": stats([(d, a[0], b[0]) for d, (a, b) in candidate]),
            "binary": stats([(d, binary(a), binary(b)) for d, (a, b) in candidate]),
            "after": sum(binary(a) for d, (a, b) in candidate),
            "before": sum(binary(b) for d, (a, b) in candidate),
        }
    return out


def main():
    trials = list(american())
    assert len(trials) == 42
    result = {
        "replay": inject(trials),
        "american": compare(trials),
        "hooded": compare(list(hooded(1))),
    }
    print(
        [
            (k, v["hits"], v["n"], round(v["rate"], 3))
            for k, v in result["replay"].items()
        ]
    )
    for s in ["american", "hooded"]:
        for label, z in result[s].items():
            print(
                s,
                label,
                z["score"]["n"],
                z["after"],
                z["before"],
                np.round(z["score"]["difference"], 2),
                z["score"]["tail"],
            )
    save(HERE / "results.json", result)


if __name__ == "__main__":
    main()
