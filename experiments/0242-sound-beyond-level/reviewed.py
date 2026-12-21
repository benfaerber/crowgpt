"""One fixed-length patch per one-second review, without an acoustic gate."""

import hashlib
import json
import os
import pickle
import sqlite3
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
from scipy.signal import sosfilt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "0237-begging-within-bird"))
from patches import HOP, LENGTH, PASS, SR, B, represent

# isort: split
from marked import DATA, Run, by, file_path, rows

OUT = DATA / "experiments" / HERE.name
LIBRARIES = {"library-1": "macaulay", "library-2": "xeno_canto"}


def trained():
    B.head()
    e = sys.modules["contexts110"]
    meta = json.loads((e.ARCHIVE_CACHE / "records.json").read_text())
    data = np.load(e.ARCHIVE_CACHE / "features.npz")
    committed = {
        (r["source"], str(r["source_ref"])): r["context"]
        for r in json.loads(e.ARCHIVE_LABELS.read_text())
        if r["witnessed"]
    }
    used = {
        (r["source"], str(r["source_ref"]))
        for i, r in enumerate(meta)
        if r["slug"] == "american-crow"
        and r["witnessed"]
        and data["has_clean"][i]
        and r["context"] in e.ARCHIVE_CONTEXT
        and committed.get((r["source"], str(r["source_ref"]))) == r["context"]
    }
    return used


def sections():
    labels = json.loads((ROOT / "pipelines/ingest/crowtools/labels.json").read_text())
    db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
    marked = {r["id"] for r in rows(False)}
    previous = trained()
    exclusions = Counter()
    eligible = []
    for ident, v in labels["labels"].items():
        if not v.get("reviewed") or "begging" not in v:
            exclusions["missing_review"] += 1
            continue
        key, a, b = ident.rsplit("-", 2)
        source = LIBRARIES.get(labels["libraries"].get(key))
        assert int(b) - int(a) == 1
        if (source, key) in previous:
            exclusions["trained"] += 1
            continue
        rr = db.execute(
            "select id,file_path,slug,recordist from recordings where source=? and source_ref=? and downloaded=1",
            (source, key),
        ).fetchall()
        if len(rr) != 1 or rr[0][2] != "american-crow":
            exclusions["missing_or_other_species"] += 1
            continue
        n, path, _, who = rr[0]
        if n in marked:
            exclusions["marked"] += 1
            continue
        if not file_path(path).is_file():
            exclusions["absent"] += 1
            continue
        if v["crowCount"] == 0 and any(
            v.get(k) for k in ("begging", "alert", "mob", "rattle", "softSong", "scold")
        ):
            exclusions["conflicting_zero"] += 1
            continue
        u = hashlib.sha256((who or "").strip().lower().encode()).hexdigest()[:20]
        eligible.append(
            {
                "id": n,
                "path": path,
                "rec": u,
                "start": int(a),
                "beg": v["begging"],
                "crow": v["crowCount"] > 0,
                "flags": v,
            }
        )
    db.close()
    return eligible, {
        "total": len(labels["labels"]),
        "excluded": dict(exclusions),
        "training_0110": len(previous),
        "to_read": len(eligible),
    }


def strongest(wav):
    n = len(wav) // HOP
    if n < 9:
        return
    y = sosfilt(PASS, wav[: n * HOP])
    e = np.mean(y.reshape(n, HOP) ** 2, 1)
    z = np.convolve(e, np.ones(9) / 9, "valid")
    j = int(np.argmax(z))
    return j * HOP, 10 * np.log10(z[j] + 1e-14)


def extract(frags):
    out = []
    with sf.SoundFile(file_path(frags[0]["path"])) as f:
        rate = f.samplerate
        for r in sorted(frags, key=lambda x: x["start"]):
            start = rate * r["start"]
            if start >= len(f):
                continue
            # Decode from before the target to reduce compressed-file seek artifacts.
            a = max(0, start - rate)
            f.seek(a)
            x = f.read(start - a + rate, dtype="float32", always_2d=True).mean(1)[
                start - a :
            ]
            y = soxr.resample(x, rate, SR)
            pos = strongest(y)
            if pos is None:
                continue
            j, level = pos
            patch = y[j : j + LENGTH]
            out.append(
                r
                | {
                    "level": level,
                    "pos": j,
                    "x": represent(patch),
                    "sha": hashlib.sha256(patch.tobytes()).hexdigest(),
                }
            )
    return out


def data():
    return pickle.loads((OUT / "sections.pkl").read_bytes())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    g, meta = sections()
    jobs = list(by(g, "id").values())
    print(meta, len(jobs), flush=True)
    h = []
    with (
        Run("0242 reviewed seconds", ["embed"]).stage("embed") as stage,
        ProcessPoolExecutor(5, initializer=B.init) as pool,
    ):
        for i, z in enumerate(pool.map(extract, jobs, chunksize=2), 1):
            h.extend(z)
            if i % 15 == 0 or i == len(jobs):
                stage.update(i, len(jobs))
    meta["too_short"] = len(g) - len(h)
    meta["decoded"] = len(h)
    (OUT / "sections.pkl").write_bytes(pickle.dumps((h, meta), protocol=5))
    print(meta, Counter((r["beg"], r["crow"]) for r in h))


if __name__ == "__main__":
    main()
