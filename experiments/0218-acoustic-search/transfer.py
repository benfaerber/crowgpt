"""Measure the new acoustic components around independent American Crow labels."""

import hashlib
import re
import sqlite3
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0216-fast-clock"))
sys.path.insert(0, str(HERE.parent / "0217-after-the-coo"))
from fast import metrics

# isort: split
from importlib import util

from paired import qualified, save, stats, tone
from pulse import F, analyze, pulse_envelope
from rattle import LabelCorpus

spec = util.spec_from_file_location(
    "cooclick", str(HERE.parent / "0217-after-the-coo/run.py")
)
click = util.module_from_spec(spec)
spec.loader.exec_module(click)
OUT = F.DATA / "experiments" / HERE.name


__all__ = [
    "collect",
    "episode",
    "files",
    "readwindow",
    "select",
    "stats",
    "test",
    "tone",
]


def files():
    db = sqlite3.connect(f"file:{F.DATA}/corvid.db?mode=ro", uri=True)
    refs = {"library-1": "macaulay", "library-2": "xeno_canto"}
    rows = {}
    for t in LabelCorpus().labeled_segments():
        if t.flags.get("crowCount") not in (1, 2, 4):
            continue
        v = db.execute(
            "select id,recordist,slug from recordings where source=? and source_ref=?",
            (refs[t.library], t.file_id),
        ).fetchone()
        if not v or v[2] != "american-crow" or not v[1]:
            continue
        name = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", v[1]).casefold())
        if name in ("", "unknown", "anonymous", "anon"):
            continue
        who = hashlib.sha256(name.encode()).hexdigest()[:16]
        row = rows.setdefault(
            v[0],
            {
                "id": v[0],
                "who": who,
                "half": int(who, 16) % 2,
                "path": t.audio_path,
                "segments": [],
            },
        )
        row["segments"].append(
            {
                "time": int(t.start),
                "positive": bool(t.flags.get("rattle")),
                "single": t.flags["crowCount"] == 1,
            }
        )
    db.close()
    return rows


def readwindow(f, time):
    rate = f.samplerate
    start = max(time - 4, 0)
    f.seek(start * rate)
    y = f.read(rate * (time + 5 - start), dtype="float32", always_2d=True).mean(1)
    return soxr.resample(y, rate, 16000), start


def episode(y, offset, t):
    env = pulse_envelope(y)
    z = {
        **t,
        "global_start": t["first"] + 500 * offset,
        "global_end": t["last"] + 500 * offset,
    }
    if t["n"] >= 10:
        z["tempo"] = metrics(2 * np.array(t["pulses"]))
    for name, sign in [("after", 1), ("before", -1)]:
        z[name + "_click"] = click.clicks(env, t, sign)
    z["paired"] = t["first"] >= 175 and len(env) - t["last"] >= 175
    return z


def test(r):
    data = []
    with sf.SoundFile(r["path"]) as f:
        for s in r["segments"]:
            if s["time"] * f.samplerate >= len(f):
                continue
            y, start = readwindow(f, s["time"])
            t = (s["time"] - start) * 500
            g = analyze(y)
            overlaps = [
                z for z in g if min(z["last"], t + 500) - max(z["first"], t) >= 100
            ]
            a = next((u for u in overlaps if qualified(u)), None)
            weak = next((u for u in overlaps if qualified(u, True)), None)
            item = s | {"n": len(overlaps), "weak": weak is not None}
            if a:
                item["train"] = episode(y, start, a)
            data.append(item)
    return {k: v for k, v in r.items() if k not in ("path", "segments")} | {
        "segments": data
    }


def collect():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = list(files().values())
    data = []
    with (
        F.Run("0218 independent American Crow", ["time labels"]).stage(
            "time labels"
        ) as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, r in enumerate(pool.map(test, jobs, chunksize=3), 1):
            data.append(r)
            if i % 20 == 0 or i == len(jobs):
                stage.update(i, len(jobs))
    save(OUT / "events.json", data)


if __name__ == "__main__":
    collect()


def select(d, flag=True, single=False):
    g = []
    rows = []
    for r in d:
        segs = [
            s
            for s in r["segments"]
            if s["positive"] == flag and (not single or s["single"])
        ]
        if not segs:
            continue
        rows.extend(segs)
        hit = [s for s in segs if s.get("train")]
        g.append((r, max(hit, key=lambda q: q["train"]["strength"]) if hit else None))
    return g, rows
