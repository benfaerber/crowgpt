import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0510-how-long-it-lasts"))
import lasts as la  # isort: skip

from math import gcd

import numpy as np
import soundfile as sf
from scipy import signal

mo = la.mo
tc = la.tc
Run = la.Run
RATE = la.RATE

OUT = tc.DATA / "experiments" / HERE.name
BANDS = [(1, 10), (12, 23), (25, 50), (50, 100), (100, 200), (200, 400), (400, 700), (700, 3200)]
FAST = "12-23"


def convert(x, old, new):
    g = gcd(old, new)
    return signal.resample_poly(x, new // g, old // g, window=("kaiser", 10.0), padtype="line")


def filt(x, sr, lo, hi, order=6):
    return signal.sosfiltfilt(
        signal.butter(order, [lo, hi], btype="bandpass", fs=sr, output="sos"), x, axis=0
    )


def measure(path, notify=lambda _: None):
    with sf.SoundFile(path) as f:
        rate = f.samplerate
        duration = round(len(f) / rate)
        assert duration * rate == len(f) and f.channels == 1
        wide = np.empty((duration, 10000), float)
        clips = []
        for lo in range(0, duration, 30):
            end = min(lo + 30, duration)
            start = max(0, lo - 1)
            f.seek(start * rate)
            x = f.read((end - start + 1) * rate)
            central = x[(lo - start) * rate : (end - start) * rate]
            n = len(central) * RATE // rate
            frames = np.rint(np.arange(n + 1) * rate / RATE).astype(int)
            clips.append(np.add.reduceat((central <= -1) | (central >= 32767 / 32768), frames[:-1]))
            a = convert(x - x[0], rate, 10000) + x[0]
            wide[lo:end] = a.reshape(-1, 10000)[lo - start : end - start]
            if lo % 300 == 0:
                notify(lo / duration * 0.6)
    v = wide.ravel()
    v -= np.median(v[::100])
    slow = convert(v, 10000, 2000)
    slower = convert(slow, 2000, 200)
    out = {"clips": np.concatenate(clips)}
    for i, (lo, hi) in enumerate(BANDS):
        x, sr = (slower, 200) if hi <= 50 else (slow, 2000) if hi <= 700 else (v, 10000)
        y = filt(x, sr, lo, hi)
        key = f"{lo}-{hi}"
        out[key] = tc.rms(y, sr).astype("f4")
        if key == FAST:
            out["signed"] = convert(y, sr, RATE)
        notify(0.60 + 0.40 * (i + 1) / len(BANDS))
    return out


def features(i=7, notify=lambda _: None):
    OUT.mkdir(parents=True, exist_ok=True)
    path = tc.paths()[0][i]
    file = OUT / f"signals{i:02}.npz"
    revision = np.array([path.stat().st_size, path.stat().st_mtime_ns, 1])
    if file.exists():
        with np.load(file, allow_pickle=False) as cache:
            if np.array_equal(revision, cache["revision"]) and path.stem == str(cache["source"]):
                return {k: cache[k] for k in cache.files if k not in ("revision", "source")}
    y = measure(path, notify)
    np.savez(file, revision=revision, source=path.stem, **y)
    return y


def extract():
    with Run("0511 Microphone vibration", ["read"]).stage("read") as st:
        return features(notify=lambda f: st.update(round(100 * f), 100))


def fast(axes):
    return filt(axes, RATE, 12, 23, 2)


def ranges(n, pos, unk):
    t = np.arange(n) / RATE
    mark = np.zeros(n, bool)
    safe = np.ones_like(mark)
    near = np.zeros_like(mark)
    for a, b in np.vstack((pos, unk)):
        safe[(t >= a - 5) & (t <= b + 5)] = False
        mark[(t >= a) & (t < b)] = True
        near[(t >= a - 0.10) & (t < a + 0.10)] = True
    safe[: 30 * RATE] = False
    safe[-30 * RATE :] = False
    return safe, mark, near


def correlations(y, z):
    def r(a, b):
        x = a.ravel() - a.mean()
        v = b.ravel() - b.mean()
        return float(np.dot(x, v) / max(1.0e-18, np.linalg.norm(x) * np.linalg.norm(v)))

    return [r(y, z), *(r(a, b) for a, b in zip(y.T, z.T, strict=True))]


def signed(x, y, safe, mark, flight, half=5):
    s = np.arange(len(x))
    first = s < len(x) // 2
    gap = abs(s - len(x) // 2) > RATE
    lag = np.arange(-half, half + 1)
    features = x[(s[:, None] + lag) % len(x)]
    out = []
    for part in (first, ~first):
        train = gap & part & safe
        test = gap & ~part
        reg = np.linalg.lstsq(features[train], y[train], rcond=None)[0]
        fitted = features @ reg
        checks = {}
        for k, use in (
            ("away", safe),
            ("marked", mark),
            ("flight", flight & safe),
            ("other", ~flight & safe),
        ):
            use = use & test
            if use.sum() < 10:
                continue
            checks[k] = {"n": int(use.sum()), "r": correlations(y[use], fitted[use])}
        shifted = test & safe & np.roll(test & safe, 60 * RATE)
        checks["minute"] = {
            "n": int(shifted.sum()),
            "r": correlations(y[shifted], np.roll(fitted, 60 * RATE, axis=0)[shifted]),
        }
        out.append(
            {
                "test": checks,
                "lag": lag.tolist(),
                "raw_r": [
                    correlations(y[test & safe], np.tile(col[test & safe, None], (1, 3)))[1:]
                    for col in features.T
                ],
            }
        )
    return out


def envelope(x, y, use, step):
    select = use.reshape(-1, step).all(1)
    if select.sum() < 10:
        return None
    a, b = [tc.feature(v, step) for v in (x, y)]
    return tc.at(a, b, 0, select)


def signals(ax, motion, microphone, sound):
    curves = {f"{lo}-{hi}": microphone[f"{lo}-{hi}"] for lo, hi in BANDS}
    curves["oldlow"] = sound["low"]
    curves["total_motion"] = motion
    curves["fast_motion"] = np.linalg.norm(fast(ax), axis=1)
    curves["first"] = np.linalg.norm(np.diff(ax, axis=0, prepend=ax[:1]), axis=1)
    curves["second"] = np.linalg.norm(np.diff(ax, n=2, axis=0, prepend=ax[:1], append=ax[-1:]), axis=1)
    hp = signal.butter(3, 12, btype="highpass", fs=RATE, output="sos")
    curves["causal"] = np.linalg.norm(signal.sosfilt(hp, ax, axis=0), axis=1)
    return curves


def report(st):
    ax, motion, pos, unk, sound = mo.inputs()
    m = features()
    safe, mark, near = ranges(len(motion), pos, unk)
    flight = tc.load("m", 12)["labels"][27 : 27 + len(motion)] == 1
    y = fast(ax)
    curves = signals(ax, motion, m, sound)
    clips = m["clips"]
    signed_fit = signed(m["signed"], y, safe, mark, flight)
    corr = {}
    spans = {"away": safe, "flight": flight & safe, "other": ~flight & safe, "marked": mark, "at": near}
    for k, x in curves.items():
        corr[k] = {
            p: [envelope(x, curves["fast_motion"], mask, step) for step in (1, 5)]
            for p, mask in spans.items()
        }
    for i in range(3):
        corr[f"a{i}"] = {
            p: [envelope(m[FAST], abs(y[:, i]), mask, step) for step in (1, 5)]
            for p, mask in spans.items()
        }
    out = {
        "clips": {
            p: [int(clips[mask].sum()), int(np.count_nonzero(clips[mask])), int(mask.sum())]
            for p, mask in spans.items()
        },
        "signed": signed_fit,
        "correlations": corr,
    }
    out["pass"] = all(a["test"]["away"]["r"][0] >= 0.35 for a in signed_fit)
    t = pos[:, 0]
    g = mo.group_by(t, 20)
    out["events"] = {}
    for j, (key, v) in enumerate(curves.items()):
        w = mo.windows(v[:, None], t)
        sc = mo.compute(w, g)
        sc["profile"] = np.median(w[:, mo.MID, :, 0], 0).tolist()
        out["events"][key] = sc
        st.update(j + 1, len(curves) + 2)
    durations = la.test(pos, unk, curves)
    out["durations"] = {k: v["change"] for k, v in durations.items() if k in curves}
    st.update(len(curves) + 1, len(curves) + 2)
    return out


def main():
    job = Run("0511 Sound and vibration", ["signals", "compare"])
    with job.stage("signals") as st:
        features(notify=lambda f: st.update(round(100 * f), 100))
    with job.stage("compare") as st:
        out = report(st)
        (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
