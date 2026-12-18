import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0516-which-backpack"))
import backpack as bp  # isort: skip

import csv

import numpy as np
import soundfile as sf
from scipy import fft, signal

SR = bp.SR
Run = bp.Run


def xcorr(backs, room):
    """[Sensor, mic, shift]. Same full segment at every lag."""
    n = len(backs)
    size = fft.next_fast_len(len(room) + n - 1, real=True)
    y = backs.T - backs.mean(0)[:, None]
    x = room.T
    fy = fft.rfft(y[:, ::-1], n=size)
    fx = fft.rfft(x, n=size)
    ab = fft.irfft(fy[:, None, :] * fx[None, :, :], n=size)[:, :, n - 1 : len(room)]

    def roll(z):
        pref = np.c_[np.zeros(len(z)), z.cumsum(1)]
        return pref[:, n:] - pref[:, :-n]

    aa = np.sum(y * y, 1)[:, None, None]
    bb = (roll(x * x) - roll(x) ** 2 / n)[None]
    den = np.sqrt(np.maximum(aa * bb, 0.0))
    return np.divide(ab, den, out=np.zeros_like(ab), where=den > 1.0e-18)


def band(x, limits=(700, 3200), sr=SR):
    return signal.sosfiltfilt(signal.butter(4, limits, fs=sr, btype="bandpass", output="sos"), x, axis=0)


def scan(x, a, b, offset=0, radius=0.005, sr=SR):
    n = round(radius * sr)
    y = x[a:b, :2]
    t = a + round(offset * sr)
    if t + b - a + n > len(x):
        t = a - round(offset * sr)
    assert t - n >= 0 and t + b - a + n <= len(x)
    z = x[t - n : t + b - a + n, 2:6]
    r = abs(xcorr(y, z))
    return r.max(2), r.argmax(2) - n


def all_rows():
    with (bp.ROOT / "calls.csv").open() as f:
        table = list(csv.DictReader(f))
    records = []
    for row in table:
        t, u = float(row["onset"]), float(row["offset"])
        if not 0 < t < u < 120:
            continue
        num = int(t // 15)
        t -= 15 * num
        u -= 15 * num
        if t < 0.5 or t >= 14.5 or u >= 14.99:
            continue
        who = row["individual"]
        label = row["clustername"]
        if who not in ("bird1", "bird2"):
            continue
        k = int(who[-1]) - 1
        h = int(row["channelIndex"])
        if label == "crosstalk":
            kind = label
        elif label not in ("clean", "consolidated", "unpair"):
            continue
        elif h == k:
            kind = label
        elif h >= 2:
            kind = "mic"
        else:
            kind = "conflict"
        records.append((num, t, u, k, kind))
    return records


def check(waves, rows, limits=(700, 3200), offset=0, radius=0.005):
    f = [band(x[:, :6], limits) for x in waves]
    scores = []
    shifts = []
    for i, t, u, k, _ in rows:
        s, a = scan(f[i], round(SR * t), round(SR * u), offset, radius)
        scores.append(s[[k, 1 - k]])
        shifts.append(a[[k, 1 - k]])
    return np.stack(scores), np.stack(shifts)


def summary(score, shift, mask):
    v = score[mask]
    if not len(v):
        return {"n": 0}
    margin = v[:, 0] - v[:, 1]
    win = bp.wins(margin.mean(1))
    return {
        "n": len(v),
        "hits": float(win.sum()),
        "per_mic": bp.wins(margin).sum(0).tolist(),
        "unanimous": int((margin > 1.0e-10).all(1).sum()),
        "against": int((margin < -1.0e-10).all(1).sum()),
        "median": np.median(v.mean(2), 0).tolist(),
        "delta": np.quantile(margin.mean(1), [0.1, 0.5, 0.9]).tolist(),
        "delay_ms": np.quantile(shift[mask, 0] * 1000 / SR, [0.1, 0.5, 0.9]).tolist(),
    }


def group_summary(score, shift, rows, misses):
    box = np.array([i + 1 for i, t, u, k, v in rows])
    sensor = np.array([k for i, t, u, k, v in rows])
    cat = np.array([v for i, t, u, k, v in rows])
    good = cat == "clean"
    target = np.array([(i, round(t * SR), h) in misses for i, t, u, h, k in rows]) & good
    rest = good & ~target
    out = {"weak": summary(score, shift, target), "other": summary(score, shift, rest)}
    out["channel_zero"] = summary(score, shift, good & (box == 2) & (sensor == 0))
    out["status"] = {key: summary(score, shift, cat == key) for key in np.unique(cat)}
    out["pairs"] = [summary(score, shift, good & (box == i)) for i in range(1, 9)]
    out["by_sensor"] = [summary(score, shift, good & (sensor == i)) for i in [0, 1]]
    out["pair_mean"] = float(np.mean([a["hits"] / a["n"] for a in out["pairs"]]))
    return out


def main():
    rows = all_rows()
    x, sr = sf.read(bp.ROOT / "ZF_pairs.wav")
    assert sr == SR
    data = x.reshape(8, -1, 7)
    e = bp.inputs()
    d = e["700-3200_self"] - e["700-3200_other"]
    errors = bp.region(d) < 0
    wrong = errors & e["clean"]
    assert (e["group"][wrong] == 2).all() and np.bincount(e["sensor"][wrong]).tolist() == [23, 1]
    misses = {
        (int(i) - 1, round(t * SR), int(h))
        for i, t, h in zip(e["group"][wrong], e["time"][wrong], e["sensor"][wrong], strict=True)
    }
    out = {}
    with Run("0517 Body signals and the room", ["compare"]).stage("compare") as st:
        for j, (label, options) in enumerate(
            [
                ("main", {}),
                ("shift", {"offset": 1}),
                ("wide", {"limits": (300, 6000)}),
                ("delay", {"radius": 0.010}),
            ]
        ):
            z, w = check(data, rows, **options)
            out[label] = group_summary(z, w, rows, misses)
            st.update(j + 1, 4)
    assert out["main"]["weak"]["n"] == 24 and out["main"]["other"]["n"] == 239
    out["passes"] = out["main"]["weak"]["hits"] >= 18 and out["main"]["other"]["hits"] >= 0.9 * 239
    (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
