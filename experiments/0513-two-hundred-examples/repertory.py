import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0512-the-other-nine-tags"))
import transfer_burst as tb  # isort: skip

import csv

import numpy as np
import soundfile as sf
from PIL import Image
from scipy import fft

vib = tb.vib
tc = vib.tc
Run = vib.Run
ROOT = tc.DATA / "research" / "outside-cooperative-repertoire"
OUT = tc.DATA / "experiments" / HERE.name
SR = 16000


def key(name):
    return name.casefold().replace("2019_", "19_")


def labels():
    with (ROOT / "manifest.csv").open() as f:
        rows = list(csv.DictReader(f))
    mapping = {}
    groups = {}
    for row in rows:
        row["id"] = int(row["id"])
        row["tag"] = mapping.setdefault(row["bird"], len(mapping))
        row["site"] = groups.setdefault(row["bird"].split("_")[1], len(groups))
        row["year"] = int(row["bird"][:4])
        label = row["label"]
        row["class"] = (
            "exceptional"
            if label.startswith("calltype")
            else ("caw" if label.startswith("caw") else ("quiet" if label.endswith("Q") else "loud"))
        )
        row["mics"] = [
            i for i, w in enumerate(tc.paths()[0], 1) if key(row["bird"]) + "_" in key(w.stem)
        ]
    assert [r["id"] for r in rows] == list(range(1, 201)) and len(mapping) == 41
    return rows


def bounds(a, threshold=150):
    assert a.shape == (200, 400, 4) and np.array_equal(
        np.flatnonzero(a[24, :310, 0] == 0)[[0, -1]], [50, 298]
    )
    blue = a[29, :, 2].astype(int) - a[29, :, 0] > threshold
    assert blue[174]
    start = 174 - np.argmax(~blue[174::-1]) + 1
    end = 174 + np.argmax(~blue[174:]) - 1
    assert start + end == 348 and 50 <= start < end <= 298
    return (np.array([start, end]) - 50) * 3 / 248


def interval(i):
    a = np.asarray(Image.open(ROOT / "marks" / f"{i:03d}.png"))
    t = bounds(a)
    assert np.array_equal(t, bounds(a, 90))
    return t


def wave(i):
    x, s = sf.read(ROOT / "audio" / f"{i:03d}.wav")
    assert s == SR and x.shape == (SR * 3,)
    return x


def signature(x, sr=SR):
    """Nonoverlapping 10 ms frames. Ignore gain and slowly varying background."""
    x = vib.convert(np.asarray(x, float), sr, SR) if sr != SR else x
    w = x.reshape(-1, 160)
    w = w - w.mean(1, keepdims=True)
    p = abs(fft.rfft(w * np.hanning(160), axis=1)) ** 2
    v = np.log(np.add.reduceat(p, [2, 6, 12, 21, 33, 60], axis=1)[:, :5] + 1e-15)
    return v


def hour_spectrum(path):
    parts = []
    with sf.SoundFile(path) as f:
        sr = f.samplerate
        for _ in range(60):
            x = f.read(60 * sr)
            parts.append(signature(x, sr))
    return np.concatenate(parts)


def match_spectra(f, q):
    """Multichannel normalized cross-correlation, subtract a mean per band."""
    n = q[0].shape[0]
    dim = fft.next_fast_len(len(f) + n - 1, real=True)
    fs = fft.rfft(f.T, dim, axis=1)

    def sums(y):
        v = np.vstack([np.zeros_like(y[:1]), np.cumsum(y, axis=0)])
        return v[n:] - v[:-n]

    norms = np.sqrt(np.maximum(1e-14, (sums(f * f) - sums(f) ** 2 / n).sum(1)))
    results = []
    for item in q:
        a = item - item.mean(0)
        z = fft.rfft(a[::-1].T, dim, axis=1)
        c = fft.irfft((fs * z).sum(0), dim)[n - 1 : len(f)] / (norms * max(1e-9, np.linalg.norm(a)))
        i = int(c.argmax())
        results.append((i / 100, float(c[i])))
    return results


def waveform(tape, query, min_samples=SR):
    """At every shift use Pearson on the actual overlap, irrespective of length."""
    m, n = len(tape), len(query)
    lags, r = tc.masked_correlation(query, tape, np.ones(n), min_samples)
    j = r.argmax()
    i = int(lags[j])
    start = max(-i, 0)
    end = min(m - i, n)
    assert end - start >= min_samples
    return i, float(r[j]), query[start:end], tape[start + i : end + i]


def segment(f, time, pad=0.08):
    sr = f.samplerate
    start = max(round((time - pad) * sr), 0)
    f.seek(start)
    raw = f.read(round((3 + 2 * pad) * sr))
    return start / sr, vib.convert(raw, sr, SR)


def search(path, examples, queries, seeds=(127.275, 1691.343, 3345.488)):
    f = hour_spectrum(path)
    with sf.SoundFile(path) as audio:
        check = [segment(audio, t, 0)[1] * 0.8 - 0.013 for t in seeds]
        assert all(len(x) == 3 * SR for x in check)
        results = match_spectra(f, [*queries, *[signature(v) for v in check]])
        out = []
        for (time, r), x in zip(results, [*examples, *check], strict=True):
            start, y = segment(audio, time)
            k, c, a, b = waveform(y, x, int(SR * 2.88))
            parts = [
                float(np.corrcoef(z, w)[0, 1])
                for z, w in zip(np.array_split(a, 3), np.array_split(b, 3), strict=True)
            ]
            out.append((time, r, start + k / SR, c, *parts))
    return np.array(out)


def prepare():
    from concurrent.futures import ThreadPoolExecutor, as_completed

    OUT.mkdir(parents=True, exist_ok=True)
    seeds = [127.275, 1691.343, 3345.488]
    examples = [wave(i) for i in range(1, 201)]
    queries = [signature(a) for a in examples]
    wav = tc.paths()[0]
    saved = OUT / "candidates.npz"
    m = [
        (w.stat().st_mtime_ns, w.stat().st_size) for w in [*wav, *sorted((ROOT / "audio").glob("*.wav"))]
    ]
    if saved.exists():
        with np.load(saved, allow_pickle=False) as d:
            if np.array_equal(m, d["key"]):
                return d["candidates"], seeds
    jobs = Run("0513 Matching reference calls", ["check"])
    matches = [None] * len(wav)
    with jobs.stage("check") as st, ThreadPoolExecutor(3) as workers:
        tasks = {workers.submit(search, p, examples, queries, seeds): i for i, p in enumerate(wav)}
        for j, job in enumerate(as_completed(tasks)):
            matches[tasks[job]] = job.result()
            st.update(j + 1, len(tasks))
    matches = np.stack(matches)
    np.savez(saved, key=m, candidates=matches)
    return matches, seeds


def pair_scan(samples, minimum=SR, update=lambda a, b: None):
    """Best Pearson correlation of every pair at any admissible displacement."""
    n, m = samples.shape
    assert minimum >= 2
    pad = fft.next_fast_len(2 * m - 1, real=True)
    freq = fft.rfft(samples, pad, axis=1)
    lag = np.arange(minimum - m, m - minimum + 1)
    a = np.maximum(lag, 0)
    b = np.minimum(m, m + lag)
    size = b - a
    sums = np.column_stack([np.zeros(n), np.cumsum(samples, axis=1)])
    aa = np.column_stack([np.zeros(n), np.cumsum(samples * samples, axis=1)])
    mean = (sums[:, b] - sums[:, a]) / np.sqrt(size)
    deviation = np.sqrt(np.maximum(1e-25, aa[:, b] - aa[:, a] - mean**2))
    results = []
    for i in range(n - 1):
        for j in range(i + 1, n, 8):
            sl = slice(j, j + 8)
            cov = fft.irfft(freq[i] * freq[sl].conj(), pad, axis=1)[:, lag]
            cov -= mean[i] * mean[sl, ::-1]
            cov /= deviation[i] * deviation[sl, ::-1]
            idx = np.argmax(cov, axis=1)
            results.extend((i, j + k, int(lag[x]), float(cov[k, x])) for k, x in enumerate(idx))
        update((i + 1) * (2 * n - i - 2) // 2, n * (n - 1) // 2)
    return sorted(results, key=lambda t: -t[3])


def overlaps():
    OUT.mkdir(parents=True, exist_ok=True)
    tag = OUT / "pair_scores.json"
    mt = [p.stat().st_mtime_ns for p in sorted((ROOT / "audio").glob("*.wav"))]
    if tag.exists():
        payload = json.loads(tag.read_text())
        if payload["times"] == mt:
            return payload["rows"]
    with Run("0513 Reference overlaps", ["pairs"]).stage("pairs") as st:
        rows = pair_scan(np.array([wave(i) for i in range(1, 201)]), update=st.update)
        tag.write_text(json.dumps({"times": mt, "rows": rows}, allow_nan=False))
    return rows


SHIFTS = np.arange(-40, 41, 5)


def level_test(c, g, draws=99999):
    labels = np.unique(g)
    w = np.stack([c[g == a].mean(0) for a in labels])
    out = w[:, 8].mean()
    rng = np.random.default_rng(513)
    null = sum(rng.choice(row, draws) for row in w) / len(w)
    dif = w[:, 8, None] - np.delete(w, 8, axis=1)
    return {
        "n": len(g),
        "units": len(labels),
        "mean": float(out),
        "ratio": float(np.exp(out)),
        "weighted": float(c[:, 8].mean()),
        "median": float(np.median(c[:, 8])),
        "higher": int((w[:, 8] > 0).sum()),
        "rank": float(((dif > 1e-10) + 0.5 * (abs(dif) <= 1e-10)).mean()),
        "tail": int((null >= out - 1e-10).sum() + 1),
        "draws": draws + 1,
        "expected": float(null.mean()),
        "null_interval": np.quantile(null, [0.025, 0.975]).tolist(),
    }


def compare(z, seconds, delay=0):
    n = np.rint(seconds * 50).astype(int)[:, None] + delay + SHIFTS
    n = np.clip(n, 12, z.shape[1] - 15)
    return np.take_along_axis(np.stack([tb.burst(x) for x in z]), n, axis=1)


def transfer(rows, periods, st):
    pool = []
    peaks = []
    for j, row in enumerate(rows):
        p = ROOT / "audio" / f"{row['id']:03d}.wav"
        x = vib.measure(p)
        pool.append(x)
        peaks.append(np.max(np.abs(wave(row["id"]))))
        st.update(j + 1, len(rows))
    tag = np.array([r["tag"] for r in rows])
    sites = np.array([r["site"] for r in rows])
    cats = np.array([r["class"] for r in rows])
    years = np.array([r["year"] for r in rows])
    present = np.array([bool(r["mics"]) for r in rows])
    bands = {k: np.stack([x[k] for x in pool]) for k in pool[0] if "-" in k}
    y = bands[vib.FAST]
    scores = compare(y, periods[:, 0])
    splits = {
        "other": ~present,
        "shared": present,
        **{str(n): years == n for n in np.unique(years)},
        **{str(k): cats == k for k in np.unique(cats)},
    }
    rms = np.sqrt(np.mean(y.astype(float) ** 2, 1))
    main = level_test(scores, tag)
    mid = np.rint(periods * 50).astype(int)
    central = []
    for row, (a, b) in zip(bands["700-3200"], mid, strict=True):
        idx = np.arange(a, b)
        e = np.mean(row[idx] ** 2)
        base = np.mean(np.r_[row[:20], row[-20:]] ** 2)
        central.append(10 * np.log10((e + 1e-20) / (base + 1e-20)))
    return {
        "main": main,
        "passes": main["mean"] > 0 and main["tail"] <= 0.05 * main["draws"],
        "site": level_test(scores, sites),
        "rms_in_pcm_steps": np.quantile(rms * 32768, [0, 0.1, 0.5, 0.9, 1]).tolist(),
        "peak_range": [float(min(peaks)), float(max(peaks))],
        "groups": {k: level_test(scores[v], tag[v]) for k, v in splits.items()},
        "lag": {str(k): level_test(compare(y, periods[:, 0], k), tag) for k in [-3, -2, -1, 1, 2, 3]},
        "band": {k: level_test(compare(x, periods[:, 0]), tag) for k, x in bands.items()},
        "window_check": {
            "higher": int(sum(s > 0 for s in central)),
            "median_db": float(np.median(central)),
        },
    }


def crosswalk(rows):
    scores, seeds = prepare()
    check = scores[:, 200:]
    pairs = overlaps()
    out = {
        "controls": {
            "n": int(np.prod(check.shape[:2])),
            "min_signature": float(check[:, :, 1].min()),
            "min_waveform": float(check[:, :, 3].min()),
            "min_part": float(check[:, :, 4:].min()),
            "max_error": float(abs(check[:, :, 2] - seeds).max()),
        },
        "pair_count": len(pairs),
        "strongest_pairs": [[i + 1, j + 1, k / SR, v] for i, j, k, v in pairs[:5]],
    }
    x = scores[:, :200]
    good = (x[:, :, 3] > 0.8) & ((x[:, :, 4:] > 0.6).sum(-1) >= 2)
    matches = []
    for i, k in np.argwhere(good):
        time, r, start, full, *parts = x[i, k]
        window = interval(k + 1) + start
        events = tc.read_calls(tc.paths()[0][i])
        close = min(events, key=lambda z: abs((z[0] + z[1]) / 2 - np.mean(window)))
        matches.append(
            {
                "mic": int(i + 1),
                "item": int(k + 1),
                "same": bool(i + 1 in rows[k]["mics"]),
                "rough": float(time),
                "start": float(start),
                "spectral": float(r),
                "full": float(full),
                "parts": [float(z) for z in parts],
                "kind": rows[k]["label"],
                "bar": window.tolist(),
                "event": list(close),
                "difference_ms": ((window - close[:2]) * 1000).tolist(),
            }
        )
    out["matches"] = matches
    out["max_other"] = float(x[:, :, 3][~good].max())
    return out


def main():
    rows = labels()
    w = np.array([interval(i) for i in range(1, 201)])
    out = {
        "tags": len({r["tag"] for r in rows}),
        "sites": len({r["site"] for r in rows}),
        "midpoint": float(abs(w.mean(1) - 1.5).max()),
        "duration": np.quantile(np.diff(w), [0, 0.5, 1]).tolist(),
        "duration_ranges": {},
        "crosswalk": crosswalk(rows),
    }
    for key in ("caw", "loud", "quiet"):
        d = np.diff(w)[[r["class"] == key for r in rows]].reshape(6, 5)
        out["duration_ranges"][key] = np.stack([d.min(1), d.max(1)], axis=1).tolist()
    with Run("0513 Reference signals", ["bands"]).stage("bands") as st:
        out["timing"] = transfer(rows, w, st)
    (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
