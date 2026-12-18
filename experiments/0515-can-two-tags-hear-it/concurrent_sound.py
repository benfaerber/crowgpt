import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0511-sound-and-vibration"))
import vibration as vib  # isort: skip

from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import combinations

import numpy as np
import soundfile as sf
from scipy import fft, ndimage

tc = vib.tc
Run = vib.Run
RATE = 50
OUT = tc.DATA / "experiments" / HERE.name


# 40 ms windows, 100 Hz bins, half-window step. Lower edge 500 Hz.
def spectrogram(x, sr):
    y = vib.convert(x - np.mean(x), sr, 12500)
    w = np.lib.stride_tricks.sliding_window_view(np.pad(y, (125, 125), "reflect"), 500)[::250]
    p = abs(fft.rfft(w * np.hanning(500), axis=1)[:, 20:220]) ** 2
    return np.log(np.maximum(1e-18, p.reshape(len(p), 50, 4).sum(2))).astype("f4")


def profile(x):
    y = x - ndimage.uniform_filter1d(x, size=31, axis=0)
    y -= y.mean(1, keepdims=True)
    y = np.clip(y, -3.0, 3.0)
    y -= y.mean(0, keepdims=True)
    return y / np.sqrt(0.4 + np.mean(y * y, 1, keepdims=True))


def bands(p):
    return [profile(p[:, :25]), profile(p[:, 25:])]


def features(i):
    path = tc.paths()[0][i]
    key = (path.stat().st_mtime_ns, path.stat().st_size)
    file = OUT / f"spec{i}.npz"
    if file.exists():
        with np.load(file, allow_pickle=False) as z:
            if np.array_equal(z["key"], key):
                return z["p"]
    with sf.SoundFile(path) as f:
        sr = f.samplerate
        x = np.concatenate([spectrogram(f.read(sr * 30), sr) for _ in range(120)])
        assert len(x) == 3600 * RATE
    np.savez(file, key=key, p=x)
    return x


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    with (
        Run("0515 Spectrotemporal changes", ["encode"]).stage("encode") as st,
        ThreadPoolExecutor(3) as workers,
    ):
        for i, job in enumerate(as_completed([workers.submit(features, i) for i in range(10)])):
            job.result()
            st.update(i + 1, 10)


def encode(x):
    return fft.rfft(np.ascontiguousarray(x.T), fft.next_fast_len(2 * len(x) - 1, real=True), axis=1)


def corr(a, b, n, minimum):
    lag = np.arange(-n + minimum, n - minimum + 1)
    size = fft.next_fast_len(2 * n - 1, real=True)
    r = fft.irfft((b * a.conj()).sum(0), size)[lag]
    return lag, r / np.sqrt(n - abs(lag))


def summary(v):
    return (v - np.mean(v)) / np.std(v)


def locations(v, h, k):
    i = int(np.argmax(v))
    j = int(np.argmax(h[max(i - 5, 0) : i + 6]) + max(i - 5, 0))
    return {
        "lag": int(k[i]),
        "score": float(v[i]),
        "verify_lag": int(k[j]),
        "verify": float(h[j]),
        "best_verify": float(h.max()),
        "best_lag": int(k[np.argmax(h)]),
    }


def distinct(x, y, offset):
    a = max(-offset, 0)
    b = max(offset, 0)
    n = min(len(x) - a, len(y) - b) // (10 * RATE)
    h = n * 10 * RATE
    tx = x[a : a + h].reshape(n, -1)
    ty = y[b : b + h].reshape(n, -1)
    r = (tx * ty).sum(1) / np.maximum(1e-10, np.linalg.norm(tx, axis=1) * np.linalg.norm(ty, axis=1))
    return [[a / RATE + 10 * int(i), float(r[i])] for i in np.argsort(-r)[:4]]


def marks(i):
    return np.array([[a, b - a] for a, b, type_ in tc.read_calls(tc.paths()[0][i]) if type_ == "POS"])


def mark_lag(a, b, n, minimum):
    k = n - minimum
    keep = abs(b[:, 1, None] - a[:, 1]) <= 0.12
    lag = np.rint((b[:, 0, None] - a[:, 0]) * RATE).astype(int)[keep]
    cnt = np.bincount(lag[abs(lag) <= k] + k, minlength=2 * k + 1)
    values = np.convolve(cnt, np.ones(5, int), "same")
    return int(values.argmax()), int(values.max())


def compare(i, j, transforms, src, labels=None, minimum=RATE * 120):
    a, b = transforms[i], transforms[j]
    n = len(src[i][0])
    lag, low = corr(a[0], b[0], n, minimum)
    _, high = corr(a[1], b[1], n, minimum)
    v, h = summary(low), summary(high)
    result = {"pair": [i + 1, j + 1]}
    for key, p, q in (
        ("main", v, h),
        (
            "smooth",
            summary(ndimage.uniform_filter1d(low, 11)),
            summary(ndimage.uniform_filter1d(high, 11)),
        ),
    ):
        r = locations(p, q, lag)
        r["top"] = distinct(src[i][1], src[j][1], r["verify_lag"])
        result[key] = r
    if labels is not None:
        k, count = mark_lag(labels[i], labels[j], n, minimum)
        sample = slice(max(0, k - 5), k + 6)
        result["marks"] = {
            "count": count,
            "lag": int(lag[k]),
            "low": float(v[sample].max()),
            "high": float(h[sample].max()),
        }
    return result


def part(i, t, n):
    with sf.SoundFile(tc.paths()[0][i]) as f:
        f.seek(f.samplerate * t)
        x = f.read(f.samplerate * n)
        assert f.samplerate == 46875
        return x - x.mean()


def add_shared(ratio, seconds=300, delay=13):
    # Mix the same five eight-second windows into unrelated soundscapes.
    x = part(4, 500, seconds)
    y = part(9, 100, seconds)
    for j, t in enumerate([310, 485, 795, 1640, 1710]):
        z = part(7, t, 8)
        for host, dt in ((x, 0), (y, delay)):
            s = (40 + j * 50 + dt) * 46875
            q = host[s : s + len(z)]
            q += z * (q.std() * ratio) / z.std()
    signals = [bands(spectrogram(z, 46875)) for z in (x, y)]
    r = compare(0, 1, [[encode(v) for v in g] for g in signals], signals)
    anchors = np.array([41.0, 91, 141, 191, 241])
    same = near_marks(*signals, anchors, anchors + delay + np.arange(-2, 3) / RATE)
    return {"ratio": ratio, "delay": delay, "main": r["main"], "smooth": r["smooth"], "patch": same}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    job = Run("0515 Two microphones at one site", ["data", "compare", "check"])
    with job.stage("data") as st:
        src = []
        transforms = []
        for i in range(10):
            src.append(bands(features(i)))
            transforms.append([encode(x) for x in src[-1]])
            st.update(i + 1, 10)
        labels = [marks(i) for i in range(10)]
    with job.stage("compare") as st, ThreadPoolExecutor(4) as workers:
        tasks = [
            workers.submit(compare, i, j, transforms, src, labels) for i, j in combinations(range(10), 2)
        ]
        results = []
        for k, job_ in enumerate(as_completed(tasks)):
            results.append(job_.result())
            st.update(k + 1, len(tasks))
    results.sort(key=lambda v: -v["main"]["score"])
    with Run("0515 Shared windows", ["local"]).stage("local") as st:
        for k, z in enumerate(results):
            i, j = [x - 1 for x in z["pair"]]
            z["patch"] = near_marks(src[i], src[j], labels[i][:, 0], labels[j][:, 0])
            st.update(k + 1, len(results))
    with job.stage("check") as st:
        controls = []
        for i, v in enumerate((1.0, 0.3, 0.1)):
            controls.append(add_shared(v))
            st.update(i + 1, 3)
    out = {"pairs": results, "controls": controls}
    (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out


def vector(x, frames):
    data = x[frames[:, None] + np.arange(-40, 60)[None, :]].reshape(len(frames), -1)
    return data / np.maximum(1.0e-12, np.linalg.norm(data, axis=-1, keepdims=True))


def near_marks(a, b, ta, tb):
    """Find spectrally similar two-second windows near marks. Require a second episode."""
    i = np.rint(ta * RATE).astype(int)
    j = np.rint(tb * RATE).astype(int)
    assert min(i.min(), j.min()) >= 46 and i.max() + 60 <= len(a[0]) and j.max() + 66 <= len(b[0])
    score = np.full((len(i), len(j)), -np.inf)
    high = np.zeros_like(score)
    lag = np.zeros_like(score)
    x = [vector(z, i) for z in a]
    for h in range(-6, 7):
        y = [vector(z, j + h) for z in b]
        lo = x[0] @ y[0].T
        hi = x[1] @ y[1].T
        agree = np.minimum(lo, hi)
        better = agree > score
        score[better] = agree[better]
        high[better] = (lo + hi)[better] * 0.5
        lag[better] = h
    # Search all candidate pairs with two matches separated by ten seconds.
    t = (j[None, :] - i[:, None] + lag).astype(int)

    def pair(row, col):
        return {
            "first": float(ta[row]),
            "second": float(tb[col]),
            "lag": int(t[row, col]),
            "weak": float(score[row, col]),
            "mean": float(high[row, col]),
        }

    maximum = pair(*np.unravel_index(score.argmax(), score.shape))
    seen = {}
    repeated = None
    for slot in np.argsort(-score.ravel()):
        r, c = divmod(slot, len(j))
        q = int(t[r, c])
        choices = [
            p for d in range(q - 5, q + 6) for p in seen.get(d, ()) if abs(ta[p[0]] - ta[r]) >= 10
        ]
        if choices:
            repeated = [pair(*max(choices, key=lambda h: score[h])), pair(r, c)]
            break
        seen.setdefault(q, []).append((r, c))
    return {"maximum": maximum, "repeat": repeated}
