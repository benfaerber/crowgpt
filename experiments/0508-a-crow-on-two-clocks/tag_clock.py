import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "crowgpt" / "src"))
from crowgpt.progress import Run  # isort: skip

import csv
import itertools
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import soundfile as sf
from scipy import signal

DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
ROOT = DATA / "research" / "outside-carrion-crow-tags"
OUT = DATA / "experiments" / HERE.name
RATE = 50
STEP = 10


def paths():
    wav = sorted((ROOT / "audio").glob("*.wav"))
    if "CROW_MOVEMENT" in os.environ:
        base = Path(os.environ["CROW_MOVEMENT"]).expanduser()
    else:
        (base,) = [
            p
            for p in DATA.glob("*/*/clip_data")
            if (p.parent / "dataset_metadata.yaml").is_file() and len(list(p.glob("*.csv"))) == 20
        ]
    motion = sorted(base.glob("*.csv"))
    assert len(wav) == 10 and len(motion) == 20
    return wav, motion


def rms(values, sr):
    """Bin energy without drift at non-integral samples per frame."""
    count = len(values) * RATE // sr
    idx = np.rint(np.arange(count + 1) * sr / RATE).astype(int)
    return np.sqrt(np.add.reduceat(values[: idx[-1]] ** 2, idx[:-1]) / np.diff(idx))


def measure_sound(path, chunk=15):
    with sf.SoundFile(path) as f:
        sr = f.samplerate
        assert f.channels == 1 and sr in (46875, 187500)
        sos = [
            signal.butter(3, band, fs=sr, btype="bandpass", output="sos")
            for band in ((20, 200), (700, 3200))
        ]
        state = None
        curves = [[], []]
        while f.tell() < len(f):
            x = f.read(chunk * sr, dtype="float64")
            if state is None:
                state = [signal.sosfilt_zi(b) * x[0] for b in sos]
            for j, b in enumerate(sos):
                y, state[j] = signal.sosfilt(b, x, zi=state[j])
                curves[j].append(rms(y, sr))
        energy = np.array([np.concatenate(w) for w in curves])
        assert energy.shape[1] == len(f) * RATE // sr and np.isfinite(energy).all()
        return {"rate": sr, "low": energy[0].astype("f4"), "high": energy[1].astype("f4")}


def measure_movement(path):
    samples = np.loadtxt(path, delimiter=",", dtype="f4")
    assert np.isfinite(samples).all() and samples.shape[1] == 5
    assert np.all(samples[:, 3] == samples[0, 3]) and np.isin(samples[:, 4], [0, 1, 2]).all()
    x = samples[:, :3]
    # High-pass each axis separately, preserving a time series for later checks.
    filtered = signal.sosfiltfilt(
        signal.butter(2, 1, btype="highpass", fs=RATE, output="sos"), x, axis=0
    )
    return {
        "axes": x,
        "movement": np.linalg.norm(filtered, axis=1).astype("f4"),
        "static": np.linalg.norm(x - filtered, axis=1).astype("f4"),
        "bird": int(samples[0, 3]),
        "labels": samples[:, 4].astype(np.int8),
    }


def cache(kind, i, path):
    tag = OUT / f"{kind}{i:02}.npz"
    saved = np.array([path.stat().st_size, path.stat().st_mtime_ns, 1])
    if tag.exists():
        with np.load(tag, allow_pickle=False) as payload:
            if np.array_equal(payload["saved"], saved) and str(payload["stem"]) == path.stem:
                return tag
    data = (measure_sound if kind == "a" else measure_movement)(path)
    np.savez(tag, **data, saved=saved, stem=path.stem)
    return tag


def prepare(st):
    OUT.mkdir(parents=True, exist_ok=True)
    wav, motion = paths()
    with ThreadPoolExecutor(max_workers=4) as workers:
        jobs = [
            workers.submit(cache, kind, i, p)
            for kind, files in (("a", wav), ("m", motion))
            for i, p in enumerate(files)
        ]
        for j, f in enumerate(as_completed(jobs)):
            f.result()
            st.update(j + 1, len(jobs))
    return wav, motion


def load(kind, i):
    with np.load(OUT / f"{kind}{i:02}.npz", allow_pickle=False) as d:
        return {k: d[k] for k in d.files}


def prepare_only():
    with Run("0508 Crow sound and movement", ["features"]).stage("features") as st:
        prepare(st)


def feature(values, step=STEP):
    n = len(values) // step
    v = values[: step * n].astype("float64").reshape(n, step)
    size = np.sqrt(np.mean(v * v, axis=1))
    floor = max(1.0e-10, np.median(size) * 0.001)
    y = np.log(np.maximum(floor, size))
    y = np.clip(y, *np.quantile(y, [0.01, 0.99]))
    return (y - y.mean()) / max(y.std(), 1e-9)


def masked_correlation(x, y, mask, min_overlap):
    """Pearson for x[t] and y[t+lag] over a binary subset of x."""
    n, m = len(x), len(y)
    lags = np.arange(min_overlap - n, m - min_overlap + 1, dtype=int)
    start = np.maximum(0, -lags)
    stop = np.minimum(n, m - lags)

    def sums(v):
        cum = np.r_[0.0, np.cumsum(v)]
        return cum[stop] - cum[start]

    def conv(a, b):
        return signal.correlate(a, b, mode="full", method="fft")[lags + n - 1]

    c = np.asarray(mask, float)
    N = sums(c)
    sx = sums(x * c)
    sy = conv(y, c)
    aa = N * sums(x * x * c) - sx * sx
    bb = N * conv(y * y, c) - sy * sy
    ab = N * conv(y, x * c) - sx * sy
    usable = (N > 1) & (aa > 1.0e-10 * N * N) & (bb > 1.0e-10 * N * N)
    r = np.divide(ab, np.sqrt(np.maximum(aa * bb, 0)), out=np.full(len(lags), -np.inf), where=usable)
    return lags, r


def at(x, y, lag, mask=None):
    i = max(0, -lag)
    j = min(len(x), len(y) - lag)
    if j - i < 2:
        return None
    a, b = x[i:j], y[i + lag : j + lag]
    if mask is not None:
        a, b = a[mask[i:j]], b[mask[i:j]]
    if len(a) < 2 or np.std(a) < 1e-9 or np.std(b) < 1e-9:
        return None
    return float(np.corrcoef(a, b)[0, 1])


def search(x, y, j, frames=5):
    mask = np.arange(len(x)) // (frames * 60) % 2 == 0
    lags, v = masked_correlation(x, y, mask, frames * 1200)
    lag = int(lags[np.argmax(v)])
    score = at(x, y, lag, mask)
    assert score is not None and abs(score - v.max()) < 1.0e-8
    return {
        "movement": j + 1,
        "train": score,
        "test": at(x, y, lag, ~mask),
        "seconds": lag / frames,
        "overlap": (min(len(x), len(y) - lag) - max(0, -lag)) / frames,
        "halves": [
            at(x, y, lag, sel)
            for sel in [np.arange(len(x)) < len(x) / 2, np.arange(len(x)) >= len(x) / 2]
        ],
    }


def rank(group):
    order = sorted(group, key=lambda r: -r["train"])
    a = order[0]
    passes = bool(
        a["train"] >= 0.55
        and a["train"] - order[1]["train"] >= 0.15
        and (a["test"] or 0) >= 0.5
        and all((r or 0) >= 0.4 for r in a["halves"])
    )
    return {
        "passes": passes,
        "top": a,
        "runner": order[1],
        "others": [[r["movement"], r["train"], r["test"], r["seconds"]] for r in order[2:]],
    }


def precise(x, y, coarse, lo, hi):
    subset = (np.arange(len(x)) >= lo * RATE) & (np.arange(len(x)) < hi * RATE)
    # Local slice with padding for the lag search.
    offset = round(coarse * RATE)
    left = max(0, lo * RATE, 2 * RATE - offset)
    right = min(hi * RATE, len(x), len(y) - offset - 2 * RATE)
    if right - left < 60 * RATE:
        return None
    a = x[left:right]
    b = y[left + offset - 2 * RATE : right + offset + 2 * RATE]
    lags, r = masked_correlation(a, b, np.ones(len(a)), len(a))
    lag = int(lags[np.argmax(r)] + offset - 2 * RATE)
    return {"seconds": lag / RATE, "score": at(x, y, lag, subset)}


def verify(i, j, coarse):
    sound = load("a", i)
    motion = load("m", j)
    x = feature(sound["low"], 1)
    y = feature(motion["movement"], 1)
    full = precise(x, y, coarse, 0, 3600)
    chunks = [precise(x, y, coarse, lo, lo + 600) for lo in range(0, 3600, 600)]
    lag = round(full["seconds"] * RATE)
    return {
        "fine": full,
        "ten_minutes": chunks,
        "high": at(feature(sound["high"], 1), y, lag),
        "static": at(x, feature(motion["static"], 1), lag),
        "minute_shifts": [at(x, y, lag + k * 60 * RATE) for k in (-1, 1)],
    }


def paired(st):
    x = [feature(load("a", i)["low"]) for i in range(10)]
    y = [feature(load("m", i)["movement"]) for i in range(20)]
    tasks = {}
    with ThreadPoolExecutor(4) as pool:
        for i, low in enumerate(x):
            for j, movement in enumerate(y):
                tasks[pool.submit(search, low, movement, j)] = i
        groups = [[] for _ in x]
        for k, f in enumerate(as_completed(tasks)):
            groups[tasks[f]].append(f.result())
            st.update(k + 1, len(tasks))
    return [rank(g) for g in groups]


def read_calls(path):
    with (ROOT / "annotations" / (path.stem + ".csv")).open() as f:
        out = []
        for r in csv.DictReader(f):
            a, b = float(r["Starttime"]), float(r["Endtime"])
            assert 0 <= a < b <= 3600 and r["Q"] in ("POS", "UNK")
            out.append((a, b, r["Q"]))
    return sorted(out)


def summarize(wav, motion, joins):
    files = []
    for p in wav:
        s = sf.info(p)
        assert s.duration == 3600
        calls = read_calls(p)
        files.append(
            {
                "rate": s.samplerate,
                "positive": sum(c == "POS" for _, _, c in calls),
                "unknown": sum(c == "UNK" for _, _, c in calls),
            }
        )
    states = np.zeros(3, int)
    lengths = []
    birds = set()
    for i in range(len(motion)):
        m = load("m", i)
        v = m["labels"]
        assert np.all((np.flatnonzero(np.diff(v)) + 1) % 250 == 0)
        states += np.bincount(v, minlength=3)
        lengths.append(len(v))
        birds.add(int(m["bird"]))
    matched = []
    for i, r in enumerate(joins):
        if not r["passes"]:
            continue
        j = r["top"]["movement"] - 1
        expected = motion[j].stem.rsplit("_", 1)
        compatible = expected[0] + "_10" + expected[1] in wav[i].stem
        start = round(r["verify"]["fine"]["seconds"] * RATE)
        y = load("m", j)["labels"]
        use = np.arange(RATE * 3600) + start
        z = np.full(len(use), -1)
        q = (use >= 0) & (use < len(y))
        z[q] = y[use[q]]
        runs = []
        cuts = np.r_[0, 1 + np.flatnonzero(z[:-1] != z[1:]), len(z)]
        for a, b in itertools.pairwise(cuts):
            if z[a] > 0:
                runs.append([a / RATE, b / RATE, int(z[a])])
        counts = {}
        for name in ("POS", "UNK"):
            onset = [z[int(RATE * a)] for a, b, c in read_calls(wav[i]) if c == name]
            counts[name] = [int(onset.count(x)) for x in (-1, 0, 1, 2)]
        matched.append(
            {
                "mic": i + 1,
                "movement": j + 1,
                "name_corresponds": compatible,
                "state_samples": [int((z == x).sum()) for x in (-1, 0, 1, 2)],
                "call_starts": counts,
                "intervals": runs,
            }
        )
    return {
        "files": files,
        "movement_lengths": lengths,
        "birds": len(birds),
        "states": states.tolist(),
        "joins": matched,
    }


def main():
    job = Run("0508 A crow on two clocks", ["signals", "offsets", "verify", "annotation"])
    with job.stage("signals") as st:
        wav, motion = prepare(st)
    with job.stage("offsets") as st:
        joins = paired(st)
    with job.stage("verify"):
        for i, r in enumerate(joins):
            if r["passes"]:
                r["verify"] = verify(i, r["top"]["movement"] - 1, r["top"]["seconds"])
    with job.stage("annotation"):
        info = summarize(wav, motion, joins)
        out = {"traces": joins, "inventory": info}
        (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
        return out
