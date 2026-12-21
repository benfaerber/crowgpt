"""A whole-panel acoustic check with no use of the marked interval."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
from cards import OUT, F, audio, catalog
from review import joined, save
from scipy.signal import butter, sosfilt
from sklearn.metrics import roc_auc_score

FS = 16000
BANDS = [(850, 2200), (2750, 6400)]
HOP = 32
W = 3 * FS
RATE = FS // HOP
FILTERS = [butter(3, b, fs=FS, btype="bandpass", output="sos") for b in BANDS]


def envelope(wave):
    out = []
    for filt in FILTERS:
        y = sosfilt(filt, wave)
        rms = np.sqrt(np.mean(y.reshape(-1, HOP) ** 2, 1) + 1e-16)
        floor = max(1e-6, np.percentile(rms, 15))
        out.append(np.log1p(rms / floor))
    return np.stack(out)


def peak(y):
    env = envelope(y)
    best = None
    for length in [160, 320, 480]:
        windows = np.lib.stride_tricks.sliding_window_view(env, length, axis=1)[:, ::10]
        x = windows - windows.mean(-1, keepdims=True)
        k = max(7, int(np.ceil(4 * RATE / length)))
        # Rectangular window, one Hz grid. Use the same phase in both bands.
        mag = np.fft.rfft(x, n=RATE, axis=-1)[:, :, k:37] / length
        agreement = np.maximum(0, (mag[0] * mag[1].conj()).real)
        sigma = np.sqrt(np.mean(x * x, -1))
        norm = np.maximum(sigma[0] * sigma[1], 1e-12)
        strength = np.sqrt(2 * agreement / norm[:, None])
        score = strength * (norm[:, None] / (norm[:, None] + 0.16)) ** 0.5
        j, p = np.unravel_index(np.argmax(score), score.shape)
        cur = (score[j, p], (j * 10 + length / 2) / RATE, p + k, length / RATE)
        best = max(cur, best) if best is not None else cur
    return best


def measure(row):
    n, at, _reverse, source = row
    x = audio(source)
    i = round(at * FS)
    y = x[i : i + W]
    y = np.pad(y, (0, W - len(y)))
    a, t, f, s = peak(y)
    b, r, fr, sr = peak(y[::-1])
    return {
        "no": n,
        "strength": a,
        "t": t,
        "hz": f,
        "window": s,
        "reverse_strength": b,
        "reverse_t": 3 - r,
        "reverse_hz": fr,
        "reverse_window": sr,
    }


def all_peaks():
    src = {r["id"]: r for r in catalog()}
    tasks = [(r["no"], r["s"], r["reverse"], src[r["id"]]) for r in joined()]
    results = []
    with (
        F.Run("0248 modulation", ["scan"]).stage("scan") as stage,
        ProcessPoolExecutor(3) as pool,
    ):
        for i, v in enumerate(pool.map(measure, tasks, chunksize=2), 1):
            results.append(v)
            if i % 10 == 0 or i == len(tasks):
                stage.update(i, len(tasks))
    save(OUT / "peaks.json", results)


def audit(g):
    import json

    peaks = json.loads((OUT / "peaks.json").read_text())
    z = []
    for r, p in zip(g, peaks, strict=True):
        assert r["no"] == p["no"]
        z.append(r | p)
    out = {}
    for key, h in [
        ("all", z),
        ("new", [r for r in z if r["kind"] == "peak"]),
        ("new_single", [r for r in z if r["kind"] == "peak" and not r["multi"]]),
        ("comparison", [r for r in z if r["kind"] == "comparison"]),
        (
            "old_R_disjoint",
            [
                r
                for r in z
                if r["kind"] == "old" and r["prior"] == "R" and r["disjoint"]
            ],
        ),
        ("center", [r for r in z if r["kind"] == "center"]),
    ]:
        item = {}
        for c in "RPX":
            v = [r for r in h if r["mark"] == c]
            if not v:
                continue
            stats = {
                "n": len(v),
                "median": np.median([r["strength"] for r in v]),
                "rates": np.percentile([r["hz"] for r in v], [10, 25, 50, 75, 90]),
            }
            if c in "RP":
                a = np.array([r["a"] - r["s"] for r in v]) - 0.05
                b = np.array([r["b"] - r["s"] for r in v]) + 0.05
                t = np.array([r["t"] for r in v])
                back = np.array([r["reverse_t"] for r in v])
                stats.update(
                    hits=sum((a <= t) & (t <= b)),
                    reverse=sum((a <= back) & (back <= b)),
                    uniform=sum((np.minimum(b, 3) - np.maximum(a, 0)) / 3),
                    shuffled=np.mean((a[:, None] <= t) & (t <= b[:, None])) * len(v),
                )
            item[c] = stats
        if "R" in item and "X" in item:
            q = [r for r in h if r["mark"] in "RX"]
            item["auc"] = roc_auc_score(
                [r["mark"] == "R" for r in q], [r["strength"] for r in q]
            )
        out[key] = item
    return out


if __name__ == "__main__":
    all_peaks()
