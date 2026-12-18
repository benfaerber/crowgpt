import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0494-did-they-hear-it-before"))
import rule_log as rl  # isort: skip

import hashlib
import io
import re
import zipfile
from collections import Counter, defaultdict

import numpy as np

Run = rl.Run
OUT = rl.ll.DATA / "experiments" / HERE.name
SOURCE = rl.ll.SOURCE

import soundfile as sf
from scipy.fft import rfft

SHIFT = 10
FRAMES = 350
BANDS = 196
MODES = ("average", "channel_1", "channel_2", "duration")


def archive():
    path = SOURCE / "adult.zip"
    if hashlib.md5(path.read_bytes()).hexdigest() != "696bb91ca90ea116468bbce85a67aa0f":
        raise ValueError("Check adult archive")
    return zipfile.ZipFile(path)


def index(z):
    out = defaultdict(lambda: defaultdict(list))
    for name in z.namelist():
        p = Path(name)
        if p.suffix != ".wav":
            continue
        v = p.stem.split("_")[0]
        fragment = re.search(r"_(?:\d{6})[-_]([A-Za-z]{2})[^-]*-(\d+)$", p.stem)
        if not fragment:
            continue
        sound = fragment[1].upper()
        out[sound, v][int(fragment[2])].append(name)
    return out


def token(name):
    sound, stim, seq, who, data = name.split("_")
    if stim != "Stim" or not seq.isdecimal() or not (len(data) == 12 and data.isdecimal()):
        raise ValueError("Expected six two-digit indices")
    return (sound.upper(), who), [int(data[i : i + 2]) for i in range(0, 12, 2)]


def audit(names, books):
    val = Counter()
    seen = set()
    first = set()
    for name in sorted(names):
        key, t = token(name)
        first.add((key, t[0]))
        val["files"] += 1
        val["without_internal_repeat"] += len(set(t)) == 6
        val["unique_first_source"] += len(books.get(key, {}).get(t[0], [])) == 1
        for i in t:
            seen.add((key, i))
            n = len(books.get(key, {}).get(i, []))
            val["missing" if n == 0 else "unique" if n == 1 else "ambiguous"] += 1
    return {**dict(val), "different_first": len(first), "different_any": len(seen)}


def samples(z, name):
    a, sr = sf.read(io.BytesIO(z.read(name)), always_2d=True)
    if sr != 44100 or a.shape[1] != 2 or not np.isfinite(a).all():
        raise ValueError("Unexpected format")
    return a


def spec(signal):
    """Time along the first dimension. 44100 Hz, ~19 ms, 44-sample hop."""
    radius = 421
    grid = np.arange(-radius, radius + 1)
    weights = np.exp(-0.5 * (grid / (len(grid) / 6)) ** 2)
    # Hold ten milliseconds of silence after the waveform so the last window can decay.
    n = min(FRAMES, (len(signal) + radius + 43) // 44)
    x = np.pad(signal, (radius, 2 * radius + 44))
    frames = np.lib.stride_tricks.sliding_window_view(x, 2 * radius + 1)[::44][:n]
    a = np.abs(rfft(frames * weights, n=864, axis=1)[:, :BANDS])
    return 20 * np.log10(np.maximum(a, 1e-12))


def positive(m):
    x = np.maximum(m - m.max() + 60, 0)
    return np.pad(x, ((0, FRAMES - len(m)), (0, 0)))


def reference(m):
    active = np.flatnonzero(m.any(0))
    assert np.array_equal(active, np.arange(len(active))) and len(active) > 0
    return positive(m[:, : len(active)].T), len(active)


def similarities(a, b):
    """Peak Pearson correlation with enough zero padding for all 21 shifts."""
    # The padded support contains both inputs at each offset.
    n = (FRAMES + 2 * SHIFT) * BANDS

    def moments(x):
        s = x.sum((1, 2))
        ss = np.sum(x**2, axis=(1, 2))
        return s[:, None], np.sqrt(ss - s * s / n)[:, None]

    am, an = moments(a)
    bm, bn = moments(b)
    assert min(an.min(), bn.min()) > 0
    ops = np.arange(-SHIFT, SHIFT + 1)
    z = np.pad(a, ((0, 0), (SHIFT, SHIFT), (0, 0)))
    p = np.stack([z[:, SHIFT + i : SHIFT + i + FRAMES] for i in ops], axis=1)
    prod = p.reshape(len(a) * len(ops), -1) @ b.reshape(len(b), -1).T
    best = prod.reshape(len(a), len(ops), len(b)).max(1)
    return (best - am @ bm.T / n) / (an @ bn.T)


def score(m, order, truth):
    best = m.max(1, keepdims=True)
    weight = np.isclose(m, best, rtol=0, atol=1e-10)
    weight = weight / weight.sum(1, keepdims=True)
    credit = (weight[:, None, :] * (truth[:, :, None] == order[None, None, :])).sum(2)
    hits = truth[:, 0, None] == order
    if not np.all(hits.sum(1) == 1):
        raise ValueError("First token must be uniquely matched")
    gold = m[hits]
    wrong = np.where(hits, -np.inf, m).max(1)
    return np.column_stack([credit, np.full(len(m), 1 / len(order)), gold, gold - wrong])


def measure(z, book, names, maps):
    gold = np.array([token(k)[1] for k in names])
    refs, sizes = zip(*(reference(maps[k]) for k in names), strict=True)
    idx = np.array([i for i, v in sorted(book.items()) for _ in v])
    signals = [samples(z, p) for _, v in sorted(book.items()) for p in v]
    assert len(signals) > 1
    duration = -np.abs(
        np.array(sizes)[:, None]
        - np.array([min(FRAMES, (len(s) + 464) // 44) for s in signals])[None, :]
    )
    out = {}
    for i, key in enumerate(MODES[:3]):
        spectrum = np.stack([positive(spec(s.mean(1) if i == 0 else s[:, i - 1])) for s in signals])
        out[key] = score(similarities(np.stack(refs), spectrum), idx, gold)
    out["duration"] = score(duration, idx, gold)
    return out


def report(group):
    return {
        k: {
            "top": v[:, :6].mean(0).tolist(),
            "chance": float(v[:, 6].mean()),
            "min_median_max_at_first": np.quantile(v[:, 7], [0, 0.5, 1]).tolist(),
            "min_median_max_margin": np.quantile(v[:, 8], [0, 0.5, 1]).tolist(),
            "unique_first_wins": int((v[:, 8] > 1e-10).sum()),
        }
        for k, v in group.items()
    }


def check():
    job = Run("0498 First recording", ["inputs", "speakers", "report"])
    with job.stage("inputs"):
        with np.load(OUT / "spectra.npz", allow_pickle=False) as f:
            maps = dict(zip(f["name"].tolist(), f["spectrum"], strict=True))
        records, _, _ = rl.read()
        training = {q.stem for r in records for q in r.rows("learning")}
        names = {q.stem for r in records for q in r.all if q.phase in rl.PHASE}
        assert set(maps) == training and len(maps) == 150 and training <= names
        by = defaultdict(list)
        for k in sorted(maps):
            by[token(k)[0]].append(k)
    with job.stage("speakers") as st, archive() as z:
        bank = index(z)
        result = {
            "training": audit(training, bank),
            "other": audit(names - training, bank),
            "all": audit(names, bank),
        }
        groups = []
        for i, (key, items) in enumerate(sorted(by.items())):
            groups.append((key[0], measure(z, bank[key], items, maps)))
            st.update(i + 1, len(by))
    with job.stage("report"):
        scores = {}
        for key in ("DC", "TE", "TH", "all"):
            subset = [v for name, v in groups if name == key or key == "all"]
            scores[key] = report({k: np.vstack([s[k] for s in subset]) for k in MODES})
        result["scores"] = scores
        result["by_label"] = [{"type": s, "results": report(g)} for s, g in groups]
        result["passes"] = all(
            v["average"]["top"][0] >= (0.90 if k == "all" else 0.75) for k, v in scores.items()
        )
        (HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
    return result
