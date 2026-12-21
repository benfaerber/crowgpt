"""Extract fixed and whole acoustic windows from existing 16 kHz decodes."""

import hashlib
import pickle
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.fft import dct, irfft, rfft

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / d)
    for d in [
        "0138-caw-endings",
        "0139-named-crows",
        "0141-caw-timing",
        "0143-predict-the-pause",
    ]
]
import features
import recover
import scan
import stream

OUT = scan.DATA / "experiments" / HERE.name
PULSE = scan.DATA / "experiments/0154-hearing-a-pause"
WINDOW = np.hanning(400).astype("f")
LEVEL = [
    "length",
    "peak",
    "mean_from_peak",
    "start",
    "finish",
    "loud_fraction",
    "peak_position",
    "level_sd",
]
COLOR = [
    "centroid",
    "spread",
    "entropy",
    "periodicity",
    "lag",
    "low_band",
    "centroid_sd",
    "color_shift",
    "entropy_shift",
    "periodicity_shift",
    "texture",
    "cep1",
    "cep2",
    "cep3",
    "cep4",
    "cep5",
    "cep6",
]


def describe(y):
    frames = np.lib.stride_tricks.sliding_window_view(y, 400)[::160]
    p = abs(rfft(frames * WINDOW, n=512))[:, 16:144].astype(float) ** 2 + 1e-15
    mass = p.sum(1)
    db = 10 * np.log10(mass)
    norm = p / mass[:, None]
    hz = norm @ scan.FREQ[16:144]
    entropy = -(norm * np.log(norm)).sum(1)
    spread = np.sqrt((norm * (scan.FREQ[None, 16:144] - hz[:, None]) ** 2).sum(1))
    ac = irfft(np.pad(norm, ((0, 0), (16, 113))), n=512, axis=1)[:, 17:97] * 256
    lag = ac.argmax(1)
    per = ac.max(1)
    n = max(1, len(frames) // 3)

    def shift(x):
        return x[-n:].mean() - x[:n].mean()

    spectrum = norm.reshape(len(norm), 16, 8).sum(2)
    ceps = dct(np.log(spectrum.mean(0) + 1e-6), norm="ortho")[1:7]
    top = db.max()
    db -= top
    envelope = [
        len(y) / 160,
        top,
        db.mean(),
        db[:n].mean(),
        db[-n:].mean(),
        np.mean(db >= -6),
        db.argmax() / len(db),
        db.std(),
    ]
    sound = [
        hz.mean(),
        spread.mean(),
        entropy.mean(),
        per.mean(),
        np.median(lag) + 17,
        norm[:, :16].sum(1).mean(),
        hz.std(),
        shift(hz),
        shift(entropy),
        shift(per),
        1 - np.sqrt(spectrum[1:] * spectrum[:-1]).sum(1).mean(),
        *ceps,
    ]
    return np.array(envelope + sound, dtype="f")


def decode(group, rid):
    if group == "named":
        r = SOLO[rid]
        return features.load(r)
    if group in ("video", "recovered"):
        src = recover.OUT / f"{'video' if group == 'video' else 'm4a'}-{rid}.pkl"
        r = pickle.loads(src.read_bytes())
        y = recover.sound(r)
    else:
        r = pickle.loads((scan.OUT / f"{rid}.pkl").read_bytes())
        y = scan.sound(r["path"])
    assert hashlib.sha256(y.tobytes()).hexdigest() == r["sha"]
    return y


def strict(args):
    (group, rid), rows = args
    y = decode(group, rid)
    out = []
    for r in rows:
        spans = r["spans"][:6]
        assert np.min(spans[:, 1] - spans[:, 0]) >= 12
        early = np.stack([describe(y[a * 160 : (a + 12) * 160]) for a, b in spans])
        whole = np.stack([describe(y[a * 160 : b * 160]) for a, b in spans])
        out.append(
            {k: r[k] for k in ["group", "rid", "who", "n", "spans", "clean"]}
            | {"early": early, "whole": whole, "date": r.get("date")}
        )
    return out


def pulse_features(y, t):
    return describe(y[(t + 2) * 160 : (t + 14) * 160])


def pulse(args):
    (group, rid), rows = args
    y = decode(group, rid)
    cache = {}
    out = []
    for who, _, t, x, labels in rows:
        t = int(t)
        ticks = [int(t - x[8] - x[1]), int(t - x[8]), t]
        for a in ticks:
            if a not in cache:
                cache[a] = pulse_features(y, a)
        desc = np.stack([cache[a] for a in ticks])
        if not out:
            assert np.array_equal(
                desc, np.stack([pulse_features(y[: (t + 14) * 160], a) for a in ticks])
            )
        bg = describe(y[(t - 15) * 160 : (t - 3) * 160])
        out.append((group, rid, who, t, x, labels, desc, bg))
    return out


def main(mode):
    global SOLO
    jobs = defaultdict(list)
    if mode == "strict":
        path = (
            scan.DATA / "experiments/0147-how-early-is-count-predictable/sequences.pkl"
        )
        for r in pickle.loads(path.read_bytes()):
            if r["group"] != "named" and r["n"] >= 3:
                jobs[r["group"], r["rid"]].append(r)
        SOLO = {r["id"]: r for r in features.solo()}
        for r in pickle.loads((features.OUT / "features.pkl").read_bytes()):
            if r["bird"] in features.PAIR and 2 <= len(r["spans"]) <= 5:
                jobs["named", r["id"]].append(
                    {
                        "group": "named",
                        "rid": r["id"],
                        "who": r["bird"],
                        "date": r["date"],
                        "n": len(r["spans"]),
                        "spans": np.array(r["spans"]),
                        "clean": False,
                    }
                )
        func, dest = strict, OUT
    elif mode == "pulse":
        for group, rows in pickle.loads((stream.OUT / "candidates.pkl").read_bytes())[
            1
        ].items():
            if group in ["train", "test", "recovered", "video"]:
                for r in rows:
                    jobs[group, r[1]].append(r)
        func, dest = pulse, PULSE
    else:
        raise ValueError(mode)
    dest.mkdir(exist_ok=True, parents=True)
    data = []
    with (
        scan.Run(f"{dest.name[:4]} acoustic features", ["decode"]).stage(
            "decode"
        ) as stage,
        ProcessPoolExecutor(10) as pool,
    ):
        for i, items in enumerate(pool.map(func, jobs.items(), chunksize=4), 1):
            data.extend(items)
            if i % 100 == 0 or i == len(jobs):
                stage.update(i, len(jobs), extra=f"{len(data)} rows")
        (dest / "features.pkl").write_bytes(pickle.dumps(data, protocol=5))
    print(len(jobs), len(data))


if __name__ == "__main__":
    main(sys.argv[1])
