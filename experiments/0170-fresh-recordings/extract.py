"""Assess the frozen rules on previously excluded recordings from the local corpus."""

import hashlib
import json
import pickle
import re
import sqlite3
import subprocess
import sys
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / q) for q in ["0168-hidden-boundaries", "0143-predict-the-pause"]
]
from blind import pulse_files
from sequences import collect, recover, scan
from stream import candidates

OUT = scan.DATA / "experiments" / HERE.name


def duration(length, seconds):
    if seconds:
        return seconds
    try:
        return sum(float(t) * 60**i for i, t in enumerate(reversed(length.split(":"))))
    except (AttributeError, ValueError):
        return 0


def key(name):
    norm = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", name).casefold())
    return (
        None
        if norm in ("", "unknown", "anonymous", "anon")
        else hashlib.sha256(norm.encode()).hexdigest()[:16]
    )


def jobs():
    used = {
        int(p.stem.split("-")[-1])
        for folder, pat in [(scan.OUT, "[0-9]*.pkl"), (recover.OUT, "m4a-*.pkl")]
        for p in folder.glob(pat)
    }
    db = sqlite3.connect(f"file:{scan.DATA}/corvid.db?mode=ro", uri=True)
    prev = set()
    hashes = set()
    for rid, sha, person in db.execute(
        "select id,content_sha256,recordist from recordings"
    ):
        if rid in used:
            if sha:
                hashes.add(sha)
            if person:
                prev.add(key(person))
    records = {}
    for rid, s, person, path, length, seconds, sha, a, b, p in db.execute("""
        select r.id,r.slug,r.recordist,r.file_path,r.length,r.duration_seconds,r.content_sha256,
        d.start_seconds,d.end_seconds,d.confidence from recordings r join detections d
        on d.recording_id=r.id where r.downloaded=1 and replace(lower(d.species),' ','-')=r.slug
        and d.confidence>=.3 order by r.id,d.start_seconds"""):
        if not person or not path or rid in used or sha in hashes or not key(person):
            continue
        long = s in scan.SPECIES
        sec = duration(length, seconds)
        if (long and sec <= 300) or (
            not long and (sec < 20 or not s.endswith(("-crow", "-raven", "-jackdaw")))
        ):
            continue
        rec = records.setdefault(
            rid,
            {
                "id": rid,
                "who": key(person),
                "known": key(person) in prev,
                "species": s,
                "group": "long" if long else "new",
                "path": path,
                "sha": sha,
                "det": [],
            },
        )
        rec["det"].append((a, b, p))
    db.close()
    for r in records.values():
        if max(t[2] for t in r["det"]) < 0.5:
            continue
        p = Path(r["path"])
        if not p.exists():
            p = scan.DATA / str(p).split("/data/")[-1]
        r["path"] = p
        if not r["sha"] and p.is_file():
            r["sha"] = hashlib.sha256(p.read_bytes()).hexdigest()
        if r["sha"] in hashes:
            continue
        if r["sha"]:
            hashes.add(r["sha"])
        yield r


def read(r):
    rows = []
    seconds = 0
    # Seek to disjoint five-minute windows, keeping only ones with species evidence.
    for sec in sorted(
        {
            k * 300
            for a, b, _ in r["det"]
            for k in range(int(a // 300), int((b - 0.001) // 300) + 1)
        }
    ):
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "1",
            "-ss",
            str(sec),
            "-i",
            str(r["path"]),
            "-t",
            "300",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-f",
            "f32le",
            "-",
        ]
        raw = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False
        )
        if raw.returncode:
            continue
        y = np.frombuffer(raw.stdout, dtype="<f4")
        if len(y) < 7 * 16000:
            continue
        seconds += len(y) / 16000
        det = [
            (a - sec, b - sec, p) for a, b, p in r["det"] if a < sec + 300 and b > sec
        ]
        x, e = scan.events(scan.power(y))
        rid = (r["id"], sec)
        series = collect({"x": x, "env": e, "det": det, "id": rid, "who": r["who"]})
        t, v, _ = candidates(e)
        ok = np.zeros(len(t), bool)
        for a, b, p in det:
            if p >= 0.5:
                ok |= (a * 100 <= t + 9) & (t + 9 < b * 100)
        pulse = next(
            pulse_files([(r["who"], rid, 1, r["species"], t, v, ok)], 120, minimum=1),
            None,
        )
        rows.append(
            {
                "who": r["who"],
                "rid": rid,
                "group": r["group"],
                "known": r["known"],
                "species": r["species"],
                "series": series,
                "pulse": pulse["series"] if pulse else [],
                "sha": hashlib.sha256(raw.stdout).hexdigest(),
            }
        )
    return rows, seconds


def main():
    items = list(jobs())
    OUT.mkdir(exist_ok=True, parents=True)
    hashes = set()
    rows = []
    counts = Counter()
    with (
        scan.Run("0170 unused local recordings", ["verify"]).stage("verify") as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, (r, (blocks, seconds)) in enumerate(
            zip(items, pool.map(read, items), strict=True), 1
        ):
            tag = r["group"]
            counts[tag + "_candidates"] += 1
            if blocks:
                counts[tag + "_read"] += 1
            counts[tag + "_seconds"] += seconds
            for block in blocks:
                if block["sha"] in hashes:
                    counts["duplicates"] += 1
                    continue
                hashes.add(block["sha"])
                rows.append(block)
            if i % 10 == 0 or i == len(items):
                stage.update(i, len(items))
    (OUT / "blocks.pkl").write_bytes(pickle.dumps(rows))
    (HERE / "coverage.json").write_text(json.dumps(counts, indent=2) + "\n")
    print(len(rows), counts)


if __name__ == "__main__":
    main()
