import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0468-the-intervening-voice"))
import third_voice as tv  # isort: skip

import numpy as np
import soundfile as sf
from numpy.lib.stride_tricks import sliding_window_view
from scipy import fft, signal
from scipy.stats import rankdata

nm = tv.nm
SR = tv.ex.SR
HOP = 144
WINDOW = 4 * HOP
BAND = (2300, 4700)
LAGS = np.arange(-960, 961)
TONE = 129
VOC = -289
RADIUS = 24
GAPS = ((0.535, 0.730), (1.954, 2.167))
OUT = nm.DATA / "experiments" / HERE.name


def spectrum(x):
    n = 1 << (2 * len(x) - 1).bit_length()
    z = fft.rfft(x * np.hanning(len(x))[:, None], n=n, axis=0)
    return fft.rfftfreq(n, 1 / SR), z[:, 0] * z[:, 1].conj()


def lag(f, c, p=0.5, mode="all"):
    m = (f >= BAND[0]) & (f <= BAND[1])
    if mode in ("low", "high"):
        m &= f < 3500 if mode == "low" else f >= 3500
    if mode in ("even", "odd"):
        m &= (f // 100) % 2 == (mode == "odd")
    m &= abs(c) > 1.0e-16
    if not m.any():
        return [0, 0.0, 0.0, 0.0]
    a = np.zeros_like(c)
    a[m] = c[m] * abs(c[m]) ** (p - 1)
    corr = fft.irfft(a)[LAGS] * (len(c) - 1) / abs(a).sum()

    def peak(q):
        return float(corr[np.abs(LAGS - q) <= RADIUS].max())

    return [int(LAGS[corr.argmax()]), float(corr.max()), peak(TONE), peak(VOC)]


def envelopes(x):
    # Discard phase. Compare the two time courses of magnitude in each band.
    hop = 24
    f, _, z = signal.stft(
        x.T, SR, nperseg=WINDOW, noverlap=WINDOW - hop, nfft=2 * WINDOW, boundary=None, padded=False
    )
    a = abs(z[:, (f >= BAND[0]) & (f <= BAND[1]), :])
    a = a - a.mean(axis=-1, keepdims=True)
    n = fft.next_fast_len(2 * a.shape[-1])
    b = fft.rfft(a, n=n)
    r = fft.irfft((b[0] * b[1].conj()).sum(0), n=n)
    r /= max(1.0e-20, np.linalg.norm(a[0]) * np.linalg.norm(a[1]))
    k = np.arange(-40, 41)
    return [int(k[r[k].argmax()] * hop), float(r[k].max())]


def describe(x):
    f, c = spectrum(x)
    return {
        "samples": len(x),
        "base": lag(f, c),
        "phase": lag(f, c, 0.0),
        "raw": lag(f, c, 1.0),
        **{k: lag(f, c, mode=k) for k in ("low", "high", "even", "odd")},
        "envelope": envelopes(x),
    }


def curve(x, stage=None):
    n = (len(x) - WINDOW) // HOP + 1
    v = sliding_window_view(x, WINDOW)[::HOP]
    freqs = fft.rfftfreq(2 * WINDOW, 1 / SR)
    use = (freqs >= BAND[0]) & (freqs <= BAND[1])
    w = signal.windows.hann(WINDOW, sym=False).astype("f")
    w /= w.sum()
    z = np.zeros((n, 3))
    for j in range(0, n, 8192):
        u = v[j : j + 8192]
        m = abs(fft.rfft(u * w, n=2 * WINDOW, axis=1)[:, use])
        db = 20 * np.log10(m.max(1) + 1.0e-12)
        z[j : j + len(u), 0] = freqs[use][m.argmax(1)]
        z[j : j + len(u), 1] = db
        z[j : j + len(u), 2] = db - 20 * np.log10(np.median(m, axis=1) + 1.0e-12)
        if stage is not None:
            stage.update(j + len(u), n)
    return z


def sweeps(curves):
    # 15 points across 42 ms. Drop is the full fitted endpoint change.
    width = 15
    t = np.arange(width) - width // 2
    freq, level, peak = curves.T
    drop = -(width - 1) * np.correlate(freq, t, "valid") / (t @ t)
    ix = np.flatnonzero(drop >= 450)

    def windows(z):
        return sliding_window_view(z, width)[ix]

    ranks = rankdata(windows(freq), axis=1)
    rank0 = ranks - ranks.mean(1, keepdims=True)
    rho = (rank0 @ t) / (np.linalg.norm(rank0, axis=1) * np.linalg.norm(t))
    eligible = (
        (np.abs(rho) >= 0.8)
        & (np.median(windows(level), axis=1) >= -70)
        & (np.median(windows(peak), axis=1) >= 12)
    )
    ix = ix[eligible]
    sel = []
    blocked = np.zeros(len(curves), bool)
    for k in ix[np.argsort(-drop[ix], kind="stable")]:
        if not blocked[k]:
            sel.append(k)
            blocked[max(0, k - 50) : k + 51] = True
    out = np.array(sorted(sel), dtype=int)
    return (out + width // 2) * HOP + WINDOW // 2, drop[out]


def tape():
    _, s, seq, ix, names, _ = next(tv.excerpts())
    path = nm.filename(s)
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    assert sr == SR == 48000 and x.shape[1] == 2
    ticks = np.array([[round(t * SR / 1.0e6) for t in (m.start, m.end)] for m in seq])
    origin = ticks[ix[0], 0]
    return x, ticks, origin, seq, ix, names


def compare(x, intervals):
    out = []
    for a, b in intervals:
        rated = []
        for offset in (0, SR // 2):
            wave = np.column_stack([x[a + offset : b + offset, 0], x[a:b, 1]])
            rated.append(lag(*spectrum(wave)))
        out.append(rated)
    return np.array(out)


def summary(measure, mask):
    q = measure[mask]

    def group(arr):
        pos = arr[:, 0]
        return {
            "n": len(pos),
            "tone": int((abs(pos - TONE) <= RADIUS).sum()),
            "voice": int((abs(pos - VOC) <= RADIUS).sum()),
            "median_peak": float(np.median(arr[:, 1])) if len(pos) else None,
            "positive": int((pos > 0).sum()),
            "histogram_1ms": np.histogram(pos, np.arange(-984, 985, 48))[0].tolist(),
        }

    return [{"all": group(v), "strong": group(v[v[:, 1] >= 0.3])} for v in q.transpose(1, 0, 2)]


def main():
    labels = ["References", "Frequency sweeps", "Check delays"]
    r = nm.Run("0486 Delay of the falling whistle", labels)
    with r.stage(labels[0]):
        x, spans, t0, seq, ix, names = tape()
        first = spans[ix]
        gaps = np.round(np.array(GAPS) * SR).astype(int) + t0
        out = {
            "marked": [describe(x[a:b]) for a, b in first],
            "sweeps": [describe(x[a:b]) for a, b in gaps],
        }
    with r.stage(labels[1]) as stage:
        track = curve(x[:, 1], stage)
        centers, changes = sweeps(track)
        inside = np.abs(centers - t0) <= SR * 10
        out["near"] = (np.round((centers[inside] - t0) * 1000 / SR, 1)).tolist()
        windows = centers[:, None] + np.array([-3840, 3840])
        use = (
            (windows[:, 0] >= 0)
            & (windows[:, 1] + SR // 2 < len(x))
            & ((windows[:, 1] < t0 - SR * 10) | (windows[:, 0] > t0 + SR * 10))
        )
        windows = windows[use]
    with r.stage(labels[2]):
        measures = compare(x, windows)
        overlap = np.array([np.any((spans[:, 1] > a) & (spans[:, 0] < b)) for a, b in windows])
        groups = np.array([m.call for m in seq])
        good = (spans[:, 1] + SR // 2 <= len(x)) & (
            (spans[:, 1] < t0 - SR * 10) | (spans[:, 0] > t0 + SR * 10)
        )
        objs = spans[groups & good]
        val = compare(x, objs)
        out["all"] = summary(measures, np.ones(len(windows), bool))
        out["unmarked"] = summary(measures, ~overlap)
        out["overlap"] = summary(measures, overlap)
        out["references"] = summary(val, np.ones(len(val), bool))
        matching = np.flatnonzero(groups & good)[abs(val[:, 0, 0] - TONE) <= RADIUS]
        out["matching_names"] = {
            "female": sum(seq[q].name == names[0] for q in matching),
            "male": sum(seq[q].name == names[1] for q in matching),
            "different_callers": len({seq[q].name for q in matching}),
        }
        hit = abs(measures[:, 0, 0] - TONE) <= RADIUS
        out["tone_minutes"] = [int(v) for v in sorted(set(centers[use][hit] // (60 * SR)))]
        OUT.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            OUT / "sweep.npz",
            centers=centers[use],
            changes=changes[use],
            marks=overlap,
            measure=measures,
            other=val,
            indices=np.where(groups & good)[0],
        )
        (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
