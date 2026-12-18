"""Check jackdaw clip identities and extract 0343 voice features."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0343-voice-check")]
import extract as ex  # isort: skip
import voice  # isort: skip

Run = ex.Run
__all__ = ["Run", "features", "load", "metadata", "metadata_rows", "near_copies", "sounds", "voice"]
import csv
import hashlib
import io
import zipfile
from collections import Counter, defaultdict

import numpy as np
import soundfile as sf
from scipy import fft

DATA = ex.DATA / "research" / "outside-jackdaw-contact-calls"
OUT = ex.DATA / "experiments" / HERE.name
CACHE = OUT / "features.npz"
ARCHIVE = "9577c4f78f75b87d9d63f61c0dc9fb69ee95db1522bc1b0ad8c8ec82772f801f"
H = 397
NOISE = 67
WIDTH = 3600


def metadata_rows(archive, files):
    tables = {}
    for f in files:
        if not f.endswith(".csv"):
            continue
        fp = io.StringIO(archive.read(f).decode("utf-8-sig"))
        r = csv.DictReader(fp, delimiter=";")
        k = tuple(r.fieldnames)
        if k == ("filename", "ID", "calltype"):
            tables["label"] = list(r)
        if len(k) == 18 and k[:2] == ("file", "ID") and k[-1] == "calltype":
            tables["features"] = list(r)
    groups = tables["label"]
    measures = tables["features"]
    labels = {r["filename"]: (r["ID"], r["calltype"]) for r in groups}
    assert len(labels) == len(groups) == len(measures) == 464
    assert labels == {r["file"]: (r["ID"], r["calltype"]) for r in measures}
    columns = list(measures[0])[2:-1]
    params = {r["file"]: [float(r[k].replace(",", ".")) for k in columns] for r in measures}
    return labels, params


def sounds():
    (zpath,) = DATA.glob("*.zip")
    with zpath.open("rb") as f:
        sha = hashlib.sha256()
        for chunk in iter(lambda: f.read(1048576), b""):
            sha.update(chunk)
    assert sha.hexdigest() == ARCHIVE
    with zipfile.ZipFile(zpath) as z:
        files = [n for n in z.namelist() if not n.startswith("__MACOSX")]
        labels, params = metadata_rows(z, files)
        loc = {Path(f).name: f for f in files if f.endswith(".wav")}
        assert set(loc) == set(labels) == {f.name for f in (DATA / "audio").glob("*.wav")}
        meta = defaultdict(list)
        ids = sorted({v[0] for v in labels.values()})
        prefix = {}
        sig = []
        for name in sorted(labels):
            content = z.read(loc[name])
            assert (DATA / "audio" / name).read_bytes() == content
            h = sf.info(io.BytesIO(content))
            assert h.samplerate == 48000 and h.channels == 1 and h.subtype == "PCM_16"
            a, sr = sf.read(io.BytesIO(content), dtype="float32")
            assert sr == ex.SR and len(a) >= WIDTH and np.isfinite(a).all() and a.std() > 1e-7
            code, form, who, tag, n = Path(name).stem.split("_")
            bird, label = labels[name]
            assert "F-" + bird == who and form in ("kia", "kiak") and label in ("harmonic", "noisy")
            assert prefix.setdefault(bird, code) == code and int(n) > 0
            y = ids.index(bird)
            d = int(tag.removeprefix("T"))
            meta["name"].append(name)
            meta["hash"].append(hashlib.sha256(a.tobytes()).hexdigest())
            meta["y"].append(y)
            meta["date"].append(d)
            meta["noisy"].append(label == "noisy")
            meta["form"].append(form == "kia")
            meta["samples"].append(len(a))
            meta["published"].append(params[name])
            sig.append(a)
        assert len(set(prefix.values())) == len(ids) == 9
        info = {k: np.array(v) for k, v in meta.items()}
        assert len(set(info["hash"])) == len(sig) and np.isfinite(info["published"]).all()
        assert (info["date"][info["noisy"]] == 5).all()
        return info, sig


def metadata(info):
    y, t, m = info["y"], info["date"], info["noisy"]
    assert sorted(np.unique(t)) == [5, 6, 7] and m.sum() == NOISE and (~m).sum() == H
    return {
        "clips": len(y),
        "samples": [int(np.min(info["samples"])), int(np.max(info["samples"]))],
        "fingerprints": len(set(info["hash"])),
        "rows": [
            {
                "bird": int(i),
                "T": int(j),
                "harmonic": int(((y == i) & (t == j) & ~m).sum()),
                "noisy": int(((y == i) & (t == j) & m).sum()),
            }
            for i, j in sorted(set(zip(y, t)))
        ],
        "forms": [
            [int(((m == s) & (info["form"] == c)).sum()) for c in (True, False)] for s in (False, True)
        ],
    }


def near_copies(audio, stage=None):
    """Maximum absolute cross-correlation over all lags, using full-clip energy."""
    n = fft.next_fast_len(max(map(len, audio)) * 2 - 1, real=True)
    x = []
    for v in audio:
        u = v - v.mean()
        x.append(fft.rfft(u / np.linalg.norm(u), n=n))
    z = np.stack(x)
    top = 0.0
    summary = Counter()
    for j in range(1, len(z)):
        for start in range(0, j, 32):
            h = z[start : min(j, start + 32)] * z[j].conj()
            maximum = np.abs(fft.irfft(h, n=n)).max(1)
            top = max(top, float(maximum.max()))
            summary["pairs"] += len(maximum)
            summary["over_090"] += int((maximum >= 0.90).sum())
            summary["over_095"] += int((maximum >= 0.95).sum())
        if stage and (j % 4 == 0 or j == len(z) - 1):
            stage.update(j * (j + 1), len(z) * (len(z) - 1))
    return {**summary, "max_abs": top}


def features(info, audio, stage):
    result = defaultdict(list)
    length = np.log(info["samples"] / ex.SR)
    info["length"] = np.column_stack([length**i for i in (1, 2, 3)])
    ear = ex.Ear()
    for j, sig in enumerate(audio):
        for prefix, a in (("", sig), ("start_", sig[:WIDTH]), ("end_", sig[-WIDTH:])):
            result[prefix + "spectrum"].append(ex.spectral(a))
            result[prefix + "ear"].append(ear.embed(a))
        # Use the relative levels of the lowest 250 Hz as a nuisance check.
        low = np.abs(fft.rfft((sig - sig.mean()) * np.hanning(len(sig)), n=12000)[1:63]) ** 2
        result["low"].append(np.log(low + 1.0e-10) - np.log(low.mean() + 1.0e-10))
        result["level"].append(
            [
                float(ex.levels(sig[:, None])[0]),
                20 * np.log10(sig.std()),
                20 * np.log10(np.max(np.abs(sig))),
            ]
        )
        if j % 10 == 0 or j + 1 == len(audio):
            stage.update(j + 1, len(audio))
    for k, v in result.items():
        info[k] = np.stack(v)
        assert np.isfinite(info[k]).all()
    return info


def load():
    with np.load(CACHE, allow_pickle=False) as d:
        info = dict(d)
    metadata(info)
    return info
