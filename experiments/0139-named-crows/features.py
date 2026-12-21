"""Select single-caller archive notes and measure caw shape, rhythm and timbre."""

import hashlib
import json
import re
import sqlite3
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
from scipy.fft import dct, irfft
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0138-caw-endings"))
from scan import DATA, SR, Run, power

OUT = DATA / "experiments" / HERE.name
PAIR = ["Necklace", "Half Dome"]
CATEGORIES = ["contact", "appropriation", "attention", "reporting"]


def corpus():
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    rows = [
        (i, json.loads(raw), path)
        for i, raw, path in db.execute(
            "select id,raw,file_path from recordings where downloaded=1 and slug='hooded-crow' order by id"
        )
        if '"rmk"' in raw
    ]
    db.close()
    author = Counter(z["rec"] for _, z, _ in rows).most_common(1)[0][0]
    for i, z, path in rows:
        if z["rec"] != author:
            continue
        text = z["rmk"].replace("\r", "").split("\n\n")[0].strip()
        yield {
            "id": i,
            "date": z["date"],
            "site": z["loc"],
            "device": z["dvc"].casefold().strip(),
            "path": path,
            "text": text,
            "sex": z["sex"],
            "stage": z["stage"],
            "verified": "verif" in z["rmk"].lower() and "camera" in z["rmk"].lower(),
        }


def solo():
    for row in corpus():
        m = re.fullmatch(
            r'(?:Hooded crow \(\*Corvus cornix\*\): )?A (female|male) Hooded crow \("([^"]+)"\) calls \((contact|appropriation|attention|reporting) call\)\.',
            row["text"],
        )
        if (
            m
            and row["sex"] == m[1]
            and "?" not in m[2]
            and "juvenile" not in row["stage"]
        ):
            name = (
                m[2]
                .strip()
                .replace("Necklacee", "Necklace")
                .replace("Half dome", "Half Dome")
            )
            yield dict(**row, bird=name, kind=m[3])


def load(row):
    path = Path(row["path"])
    if not path.exists():
        path = DATA / row["path"].split("/data/")[-1]
    y, sr = sf.read(path, dtype="float32", always_2d=True)
    return soxr.resample(y.mean(axis=1), sr, SR)


def detect(p, cut=16):
    env = 10 * np.log10(np.maximum(uniform_filter1d(p.sum(1).astype(float), 5), 1e-12))
    top = np.percentile(env, 99.5)
    floor = np.percentile(env, 12)
    gate = max(top - cut, min(top - 7, floor + 9))
    a, b = np.where(np.diff(np.r_[0, env >= gate, 0]))[0].reshape(-1, 2).T
    splits = np.flatnonzero(a[1:] - b[:-1] >= 7) + 1
    intervals = list(zip(a[np.r_[0, splits]], b[np.r_[splits - 1, -1]]))
    spans = [
        (int(i), int(j))
        for i, j in intervals
        if 9 <= j - i <= 115 and env[i:j].max() >= top - 10
    ]
    return env, spans


def frames(p):
    # Each row is level invariant. The two views represent the spectral envelope
    # and the harmonic spacing, respectively. Zero lag normalizes autocorrelation.
    prob = p.astype(float) + 1e-14
    prob /= prob.sum(1, keepdims=True)
    ac = irfft(np.pad(prob, ((0, 0), (16, 112))), n=512, axis=1)
    ac = ac[:, 16:90:2] / ac[:, :1]
    log = np.log(prob[:, :128].reshape(len(p), 32, 4).sum(2) + 1e-6)
    cep = dct(log, axis=1, norm="ortho")[:, 1:17]
    return np.column_stack([cep, ac])


def voice(p):
    z = frames(p)
    return np.r_[np.mean(z, axis=0), np.std(z, axis=0)]


def describe(p, env, spans):
    a, b = np.array(spans).T
    n = len(a)
    widths = b - a
    gaps = a[1:] - b[:-1]
    peak = np.array([env[i:j].max() for i, j in spans])
    loud = peak.argmax()
    w6 = np.array([sum(env[i:j] >= m - 6) for (i, j), m in zip(spans, peak)])
    rate = np.diff(a)
    rhythm = [
        n,
        min(n, 7),
        *[float(n == k) for k in range(1, 8)],
        np.median(widths),
        np.std(widths),
        np.median(w6),
        np.std(w6),
        np.median(rate) if n > 1 else 0,
        np.std(rate) if n > 1 else 0,
        np.median(gaps) if n > 1 else 0,
        widths[-1] - widths[0],
        peak[-1] - peak[0],
    ]
    patches = []
    for i, j in spans:
        k = i + np.argmax(np.convolve(p[i:j].sum(1), np.ones(9), mode="valid"))
        patches.append(voice(p[k : k + 9]))
    bg = voice(p[np.argsort(env)[: max(10, len(p) // 5)]])
    return {
        "voice": np.median(patches, axis=0),
        "single": patches[loud],
        "bg": bg,
        "rhythm": rhythm,
        "count": rhythm[1:9],
        "patches": patches,
        "spans": spans,
    }


def extract(row):
    y = load(row)
    p = power(y)
    env, spans = detect(p)
    info = {k: v for k, v in row.items() if k not in ("path", "text")}
    info.update(sha=hashlib.sha256(y.tobytes()).hexdigest(), duration=len(y) / SR)
    return dict(**info, **describe(p, env, spans)) if spans else info


def main():
    import pickle

    OUT.mkdir(exist_ok=True, parents=True)
    rows = list(solo())
    result = []
    seen = set()
    with (
        Run("0139 named crows", ["features"]).stage("features") as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, x in enumerate(pool.map(extract, rows), 1):
            if x["sha"] not in seen:
                result.append(x)
            seen.add(x["sha"])
            if i % 40 == 0 or i == len(rows):
                stage.update(i, len(rows))
    print(len(rows), len(result), sum("voice" in x for x in result))
    with (OUT / "features.pkl").open("wb") as f:
        pickle.dump(result, f)


if __name__ == "__main__":
    main()
