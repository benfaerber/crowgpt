import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0512-the-other-nine-tags"))
import transfer_burst as tb  # isort: skip

import csv
from itertools import product

import numpy as np
import soundfile as sf
from scipy import signal

vib = tb.vib
tc = vib.tc
ROOT = tc.DATA / "research" / "outside-pair-timing"
SR = 24414
RATE = 50
Run = vib.Run


def session_rows():
    with (ROOT / "birdlist.csv").open() as f:
        keys = list(csv.DictReader(f))
    with (ROOT / "calls.csv").open() as f:
        data = list(csv.DictReader(f))
    groups = []
    for k in range(8):
        keys1 = sorted([r for r in keys if int(r["File onset"]) == 15 * k], key=lambda r: r["channelId"])
        assert [r["channelId"] for r in keys1] == ["0", "1"]
        events = []
        for row in data:
            a, b = float(row["onset"]) - 15 * k, float(row["offset"]) - 15 * k
            if not 0 <= a < b <= 15:
                continue
            h = int(row["channelIndex"])
            if h not in (0, 1) or row["individual"] != f"bird{h + 1}":
                continue
            if row["clustername"] not in ("clean", "unpair", "consolidated"):
                continue
            events.append((a, b, h, row["clustername"] == "clean", keys1[h]["sex"] == "m"))
        groups.append(np.array(sorted(events)))
    return groups


def channels(x, bands=vib.BANDS):
    def by_sensor(s):
        p = vib.convert(s - float(s.mean()), SR, 10000)
        q = vib.convert(p, 10000, 2000)
        u = vib.convert(q, 2000, 200)
        out = []
        for lo, hi in bands:
            a, sr = (u, 200) if hi <= 50 else (q, 2000) if hi <= 700 else (p, 10000)
            out.append(tc.rms(vib.filt(a, sr, lo, hi), sr))
        return np.stack(out)

    return np.stack([by_sensor(z) for z in x.T], axis=1)


def events(x, rows, number, bands=vib.BANDS):
    curves = channels(x, bands)
    skip = np.r_[np.inf, rows[1:, 0] - np.maximum.accumulate(rows[:-1, 1])]
    eligible = (rows[:, 0] >= 0.50) & (rows[:, 0] < len(x) / SR - 0.5)
    r = rows[eligible]
    n = np.rint(r[:, 0] * RATE).astype(int)
    h = r[:, 2].astype(int)
    out = {
        "time": r[:, 0],
        "duration": r[:, 1] - r[:, 0],
        "sensor": h,
        "group": np.full(len(n), number),
        "clean": r[:, 3] > 0,
        "male": r[:, 4] > 0,
        "gap": skip[eligible],
    }
    full = ((x[:, :2] <= -1) | (x[:, :2] >= 32767 / 32768)).any(1).astype(int)
    t = np.rint(r[:, 0] * SR).astype(int)
    out["saturated"] = np.array([full[u - SR // 2 : u + SR // 2].any() for u in t])
    order = np.arange(len(n))
    index = n[:, None] + np.arange(-25, 25)
    for (lo, hi), a in zip(bands, curves, strict=True):
        windows = a[:2, index].transpose(1, 0, 2)
        speaker = windows[order, h]
        partner = windows[order, 1 - h]
        mic = a[2, index]
        for name, u in (("self", speaker), ("other", partner), ("room", mic)):
            out[f"{lo}-{hi}_{name}"] = np.log(np.maximum(u, 1.0e-11))
    return out


def sign(v):
    y = np.array(v)
    stats = np.array(list(product([-1, 1], repeat=len(y)))) @ (y - 0.5)
    return {
        "n": len(y),
        "score": float(np.mean(y)),
        "above": int((y > 0.5).sum()),
        "scores": y.tolist(),
        "tail": int((stats >= np.sum(y - 0.5) - 1.0e-10).sum()),
        "total": len(stats),
    }


def wins(x):
    return (x > 1.0e-10) + 0.5 * (abs(x) <= 1.0e-10)


def region(y, offset=0):
    return y[:, 23 + offset : 30 + offset].mean(1)


def difference(y, offset=0):
    return region(y, offset) - 0.5 * (region(y, offset - 10) + region(y, offset + 10))


def summarize(e, band, keep, offset=0, raw=False, show=False):
    g = e["group"][keep]
    h = e["male"][keep]
    labels = np.unique(g)
    f = region if raw else difference
    names = ["self", "other", "room"]
    values = {k: e[band + "_" + k][keep] for k in names}
    contrast = {k: f(y, offset) for k, y in values.items()}
    d = contrast["self"] - contrast["other"]
    a = wins(d)

    def by(v):
        return np.array([v[g == i].mean(0) for i in labels])

    ans = {
        "events": len(d),
        "mean": float(a.mean()),
        "pairs": sign(by(a)),
        "keys": labels.tolist(),
        "n": [int((g == i).sum()) for i in labels],
        "per_sex": {},
    }
    separate = []
    for sex, title in enumerate(("female", "male")):
        z = h == sex
        if not z.any():
            continue
        v = [a[(g == i) & z].mean() for i in np.unique(g[z])]
        ans["per_sex"][title] = {"n": int(z.sum()), "score": float(np.mean(v))}
        separate += v
    ans["per_bird"] = float(np.mean(separate))
    if show:
        ans["profile_db"] = {k: (20 / np.log(10) * by(v).mean(0)).tolist() for k, v in values.items()}
        ans["ratios"] = {k: float(np.exp(by(v).mean())) for k, v in contrast.items()}
        ans["median_steps"] = {k: float(np.exp(np.median(v)) * 32768) for k, v in values.items()}
        ans["range"] = np.quantile(e["duration"][keep], [0.1, 0.5, 0.9]).tolist()
    return ans


def combined(rows):
    return {k: np.concatenate([r[k] for r in rows]) for k in rows[0]}


def floor(data):
    # One-sided power spectral density in squared PCM steps per Hz.
    x = data.reshape(8, -1, data.shape[1])[:, :, :3].astype(float) * 32768
    count = np.sum((x <= -32768) | (x >= 32767), axis=1)
    out = {"quantization_db": float(10 * np.log10(1 / (6 * SR))), "saturated": count.tolist()}
    for mode in ("median", "mean"):
        f, p = signal.welch(x, fs=SR, nperseg=SR // 2, axis=1, average=mode)
        out[mode] = (10 * np.log10(np.maximum(1e-16, p[:, (f >= 12) & (f < 23)].mean(1)))).tolist()
    return out


def inputs():
    data, s = sf.read(ROOT / "ZF_pairs.wav")
    assert s == SR and data.shape == (120 * SR, 7)
    groups = session_rows()
    return combined(
        [events(data[k * 15 * s : (k + 1) * 15 * s, :3], rows, k + 1) for k, rows in enumerate(groups)]
    )


def report(e):
    c = e["clean"]
    primary = summarize(e, vib.FAST, c, show=True)
    p = primary["pairs"]
    return {
        "primary": primary,
        "passes": p["score"] >= 0.6 and p["tail"] <= 0.05 * p["total"],
        "all": summarize(e, vib.FAST, np.ones_like(c), show=True),
        "break": summarize(e, vib.FAST, c & (e["gap"] >= 0.2), show=True),
        "raw": summarize(e, vib.FAST, c, raw=True),
        "no_clipping": summarize(e, vib.FAST, c & ~e["saturated"], show=True),
        "positive_control": summarize(e, "700-3200", c, raw=True),
        "floor": floor(sf.read(ROOT / "ZF_pairs.wav")[0]),
        "bands": {f"{a}-{b}": summarize(e, f"{a}-{b}", c, show=True) for a, b in vib.BANDS},
        "shift": {
            str(j * 20): summarize(e, vib.FAST, c, offset=j)
            for j in [-10, -5, -3, -2, -1, 1, 2, 3, 5, 10]
        },
    }


def main():
    with Run("0516 Which body sensor", ["check"]).stage("check"):
        out = report(inputs())
        (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
        return out
