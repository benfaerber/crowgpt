"""Decode individual annotations in the existing local catalog. Do not export IDs."""

import hashlib
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data"))
OUT = DATA / "experiments" / HERE.name
sys.path.insert(0, str(HERE.parent / "0139-named-crows"))
from features import Run, detect, power


def save(path, data):
    def native(x):
        if isinstance(x, np.ndarray):
            return x.tolist()
        if isinstance(x, np.generic):
            return x.item()
        raise TypeError(type(x))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False, default=native) + "\n")


def by(rows, *keys):
    d = defaultdict(list)
    for r in rows:
        key = tuple(r[k] for k in keys)
        d[key[0] if len(key) == 1 else key].append(r)
    return dict(d)


def file_path(path):
    p = Path(path)
    return p if p.exists() else DATA / str(p).split("/data/")[-1]


def read(r, sr=16000):
    x, native = sf.read(file_path(r["path"]), always_2d=True, dtype="float32")
    return soxr.resample(x.mean(axis=1), native, sr)


def code(s, age):
    # Exclude shortened codes and plurals. Permit two spelling errors in
    # the *word* bird, without trying to repair the individual code.
    m = re.search(
        r"\b(?:(?:bird|brid|bif) id:\s*|bird (?:is )?)([A-Z0-9]{2}[A-Z]{4}\d\d)[ .]*$",
        s,
        flags=re.IGNORECASE,
    )
    if not m or re.search(r"\b(?:or|and|overlap\w*|either)\b", s, flags=re.IGNORECASE):
        return None
    x = m.group(1).upper()
    if (x.endswith("06")) != (age == "juvenile"):
        return None
    # Treat the adjacent L/O spelling variants on the same date and
    # site as a single blocking group. Never train across this ambiguity.
    return x.replace("NEEO", "NEEL")


def metadata():
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    query = """select id,file_path,raw,date,recordist,location from recordings
             where downloaded=1 and slug='american-crow' and date like '2006-%'
             and instr(raw,'"vocalizations"')>0 order by id"""
    rows = list(db.execute(query))
    db.close()
    person = Counter(r[4] for r in rows).most_common(1)[0][0]
    for i, path, raw, date, who, loc in rows:
        if who != person:
            continue
        z = json.loads(raw)
        vs = z["vocalizations"]
        age = z.get("life_stage_display")
        sex = z.get("specimen_sex_display")
        v = vs[0] if len(vs) == 1 else {}
        bird = code(v.get("Comments", "") or "", age)
        count = v.get("Vocal Count", "")
        reason = next(
            (
                why
                for bad, why in [
                    (len(vs) != 1, "row_count"),
                    (
                        age not in ("adult", "juvenile")
                        or sex not in ("male", "female"),
                        "sex_or_stage",
                    ),
                    (not bird, "identity"),
                ]
                if bad
            ),
            None,
        )
        yield {
            "id": i,
            "path": path,
            "date": date,
            "age": age,
            "sex": sex,
            "bird": bird,
            "territory": bird[2:6] if bird else None,
            "site": hashlib.sha256(str(loc).encode()).hexdigest()[:12],
            "label": v.get("Vocalization"),
            "series": "series" in (v.get("Comments") or "").lower(),
            "babble": "babbl" in (v.get("Comments") or "").lower(),
            "count": int(count) if count and count.isdigit() else None,
            "quality": v.get("Quality"),
            "annotations": len(vs),
            "exclude": reason,
        }


def rows(strict=True):
    data = json.loads((OUT / "catalog.json").read_text())
    return [r for r in data if not strict or not r["exclude"]]


# A regularity-free peak detector. No inter-peak timing target or count cue.
PARAMS = [
    (smooth, gap, prom, limit)
    for smooth in (4, 8, 12)
    for gap in (12, 18, 24)
    for prom in (4, 7, 10, 13)
    for limit in (10, 15, 20, 25)
]


def peaks(p, params):
    smooth, gap, prom, limit = params
    env = 10 * np.log10(
        np.maximum(uniform_filter1d(p.sum(1).astype(float), smooth), 1e-12)
    )
    height = max(env.max() - limit, np.percentile(env, 10) + 5)
    return (
        find_peaks(
            np.r_[-150, env, -150], height=height, prominence=prom, distance=gap
        )[0]
        - 1
    )


def possible(p):
    vals = {}
    for smooth in (4, 8, 12):
        env = 10 * np.log10(
            np.maximum(uniform_filter1d(p.sum(1).astype(float), smooth), 1e-12)
        )
        for gap in (12, 18, 24):
            _, q = find_peaks(
                np.r_[-150, env, -150],
                height=np.percentile(env, 10) + 5,
                prominence=4,
                distance=gap,
            )
            for prom in (4, 7, 10, 13):
                for limit in (10, 15, 20, 25):
                    vals[smooth, gap, prom, limit] = int(
                        np.sum(
                            (q["prominences"] >= prom)
                            & (q["peak_heights"] >= env.max() - limit)
                        )
                    )
    return [vals[k] for k in PARAMS]


def generate():
    records = list(metadata())
    seen = set()
    with Run("0236 marked calls", ["catalog"]).stage("catalog") as stage:
        for j, r in enumerate(records, 1):
            x = read(r)
            assert np.isfinite(x).all() and len(x) >= 512
            sha = hashlib.sha256(x.tobytes()).hexdigest()
            if sha in seen:
                r["exclude"] = "duplicate"
            seen.add(sha)
            p = power(x)
            _, spans = detect(p)
            r.update(sha=sha, duration=len(x) / 16000, spans=spans, options=possible(p))
            if j % 50 == 0 or j == len(records):
                stage.update(j, len(records))
    save(OUT / "catalog.json", records)
