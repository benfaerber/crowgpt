"""Find short pulse trains without loading or searching the recording remarks."""

import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0218-acoustic-search"))
from transfer import (
    F,
    LabelCorpus,
    click,
    metrics,
    qualified,
    save,
    stats,
    tone,
)

# isort: split
from pulse import SR, candidates, pulse_envelope, sweep

OUT = F.DATA / "experiments" / HERE.name


__all__ = [
    "audio",
    "catalog",
    "decode",
    "generate",
    "index",
    "metrics",
    "observer",
    "scan",
    "stats",
    "strong",
    "tone",
]


def observer(name):
    norm = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", name or "").casefold())
    return (
        hashlib.sha256(norm.encode()).hexdigest()[:16]
        if norm not in ("", "unknown", "anonymous", "anon")
        else None
    )


def catalog():
    db = sqlite3.connect(f"file:{F.DATA}/corvid.db?mode=ro", uri=True)
    refs = {"library-1": "macaulay", "library-2": "xeno_canto"}
    files = {(refs[t.library], t.file_id) for t in LabelCorpus().labeled_segments()}
    known = {r["id"] for r in F.corpus()}
    actor = observer(
        db.execute(
            "select recordist from recordings where id=?", (min(known),)
        ).fetchone()[0]
    )
    participants = set()
    rows = []
    for i, name, sp, path, src, ref, day, loc, grp in db.execute(
        "select id,recordist,slug,file_path,source,source_ref,date,location,group_key from recordings where downloaded=1 and slug is not null order by id"
    ):
        who = observer(name)
        if (src, ref) in files:
            participants.add(who)
        if sp not in ("eurasian-jackdaw", "rook") and not sp.endswith(
            ("crow", "raven", "jay", "magpie")
        ):
            continue
        if not path or not who:
            continue
        prior = (src, ref) in files or i in known or who == actor
        rows.append(
            {
                "id": i,
                "species": sp,
                "who": who,
                "half": int(who, 16) % 2,
                "date": day,
                "path": path,
                "site": hashlib.sha256((loc or "").encode()).hexdigest()[:12],
                "group": grp,
                "prior": prior,
            }
        )
    det = defaultdict(list)
    for i, a, b, c in db.execute(
        """select r.id,d.start_seconds,d.end_seconds,d.confidence from recordings r join detections d on d.recording_id=r.id where d.confidence>=.3 and replace(lower(d.species),' ','-')=r.slug order by r.id, d.start_seconds"""
    ):
        det[i].append((a, b, c))
    db.close()
    for r in rows:
        r["seen_person"] = r["who"] in participants
        r["det"] = det.get(r["id"], [])
    return rows


def audio(r, limit=300, rate_out=SR):
    path = Path(r["path"])
    if not path.exists():
        path = F.DATA / r["path"].split("/data/")[-1]
    try:
        with sf.SoundFile(path) as f:
            rate = f.samplerate
            y = f.read(limit * rate, dtype="float32", always_2d=True)
        result = soxr.resample(y.mean(1), rate, rate_out)
        if len(result) >= 0.3 * rate_out:
            return result
    except (OSError, ValueError, RuntimeError):
        pass
    return decode(path, limit, rate_out)


def decode(path, limit, rate_out=SR):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-loglevel",
        "error",
        "-threads",
        "1",
        "-protocol_whitelist",
        "file,pipe",
        "-i",
        str(path),
        "-vn",
        "-t",
        str(limit),
        "-ar",
        str(rate_out),
        "-ac",
        "1",
        "-f",
        "f32le",
        "pipe:1",
    ]
    raw = subprocess.run(cmd, capture_output=True, timeout=90, check=True)
    return np.frombuffer(raw.stdout, dtype="<f4")


def strong(t):
    return bool(
        qualified(t) and t["n"] >= 10 and t["strength"] >= 24 and t["cv"] <= 0.08
    )


def scan(r):
    try:
        y = audio(r)
    except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        return {"id": r["id"], "error": type(exc).__name__}
    if len(y) < SR * 0.3 or not np.isfinite(y).all():
        return {"id": r["id"], "error": "empty_or_short"}
    digest = hashlib.sha256(y.tobytes()).hexdigest()
    item = {"id": r["id"], "sha": digest, "duration": len(y) / SR}
    if r["prior"]:
        return item
    env = pulse_envelope(y)
    hits = []
    for t in candidates(env):
        if not qualified(t, True):
            continue
        f = t["pulses"][0]
        l = t["pulses"][-1]
        conf = max(
            (prob for x, b, prob in r["det"] if x * 500 <= (f + l) / 2 < b * 500),
            default=0,
        )
        a = sweep(y, f, l, "after")
        b = sweep(y, f, l, "before")
        q = t | {"first": f, "last": l, "before": b, "after": a, "prob": conf}
        if f >= 175 and len(env) - l >= 175:
            q["clicks"] = [click.clicks(env, q, sign) for sign in [1, -1]]
        hits.append(q)
    item["trains"] = sorted(hits, key=lambda m: -m["strength"])
    return item


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    cache = OUT / "parts"
    cache.mkdir(exist_ok=True)
    jobs = catalog()
    # Group records for resumable, per-batch writes. Check IDs on reuse.
    info = []
    with (
        F.Run("0220 independent archive", ["pulse search"]).stage(
            "pulse search"
        ) as stage,
        ProcessPoolExecutor(7) as pool,
    ):
        for j in range(0, len(jobs), 280):
            group = jobs[j : j + 280]
            path = cache / f"{j}.json"
            batch = json.loads(path.read_text()) if path.exists() else []
            if [r["id"] for r in batch] != [r["id"] for r in group]:
                batch = list(pool.map(scan, group, chunksize=2))
            elif any(
                t.get("error") in ("LibsndfileError", "empty_or_short") for t in batch
            ):
                indices = [
                    k
                    for k, t in enumerate(batch)
                    if t.get("error") in ("LibsndfileError", "empty_or_short")
                ]
                for k, v in zip(
                    indices,
                    pool.map(scan, [group[k] for k in indices], chunksize=2),
                    strict=True,
                ):
                    batch[k] = v
            if batch:
                tmp = path.with_suffix(".tmp")
                tmp.write_text(json.dumps(batch, allow_nan=False))
                tmp.replace(path)
            info.extend(batch)
            stage.update(len(info), len(jobs))
    skip = {
        v["sha"] for r, v in zip(jobs, info, strict=True) if r["prior"] and "sha" in v
    }
    rows = []
    status = Counter()
    for r, t in zip(jobs, info, strict=True):
        if "error" in t:
            status[t["error"]] += 1
        elif r["prior"]:
            status["prior"] += 1
        elif t["sha"] in skip:
            status["duplicate"] += 1
        else:
            skip.add(t["sha"])
            rows.append(
                {k: v for k, v in r.items() if k not in ["path", "prior", "det"]} | t
            )
            status["included"] += 1
    (OUT / "index.json").write_text(json.dumps(rows, allow_nan=False))
    print(len(jobs), dict(status))
    save(HERE / "counts.json", dict(status))


def index():
    return json.loads((OUT / "index.json").read_text())


if __name__ == "__main__":
    generate()
