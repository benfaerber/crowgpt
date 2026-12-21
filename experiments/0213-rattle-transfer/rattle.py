"""Locate rattle-like windows with a model trained on a different species."""

import hashlib
import json
import pickle
import re
import sqlite3
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0139-named-crows"))
sys.path.insert(0, str(HERE.parents[1] / "pipelines/ingest"))
import features as F
from corpus import LabelCorpus

OUT = F.DATA / "experiments" / HERE.name
SR = 48000
WINDOW = 3 * SR


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def half(date):
    return hashlib.sha256(("rattle-213-" + date).encode()).digest()[0] % 2


def status(r):
    t = r["text"].lower()
    if "rattling noise at the beginning" in t or "sounding like a faint rattle" in t:
        return "excluded"
    if "rattl" in t:
        return "positive"
    if not re.search(r"\bcrows?\b|\bcornix\b", t):
        return "excluded"
    return "comparison"


def labels(r):
    return {
        "category": status(r),
        "half": half(r["date"]),
        "coo": bool(re.search(r"\bcoo\b", r["text"].lower())),
        "click": "click" in r["text"].lower(),
        "lc": "L.C." in r["text"],
        "mave": "Mave" in r["text"],
        "both": r["sex"] == "female, male",
    }


def head():
    full = [
        s
        for s in LabelCorpus().labeled_segments()
        if s.flags.get("crowCount") in (1, 2, 4)
    ]
    data = np.load(OUT.parent / "0109-crow-count/segments.npz")
    rows = [s for s, keep in zip(full, data["present"], strict=True) if keep]
    db = sqlite3.connect(f"file:{F.DATA}/corvid.db?mode=ro", uri=True)
    mapping = {"library-1": "macaulay", "library-2": "xeno_canto"}
    files = {(r.file_id, r.library) for r in rows}
    allowed = {
        a
        for a, b in files
        if db.execute(
            "select slug from recordings where source=? and source_ref=?",
            (mapping[b], a),
        ).fetchone()
        == ("american-crow",)
    }
    db.close()
    g = {}
    for row, x in zip(rows, data["X"], strict=True):
        if row.file_id not in allowed:
            continue
        key = (row.file_id, int(row.start) // 3)
        if key not in g:
            g[key] = [x, False]
        assert np.max(abs(g[key][0] - x)) < 1e-5
        if row.flags.get("rattle"):
            g[key][1] = True
    x, y = zip(*g.values())
    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(C=0.05, class_weight="balanced", max_iter=3000),
    ).fit(np.stack(x), y)
    info = {
        "excluded_files": len(files) - len(allowed),
        "segments": sum(r.file_id in allowed for r in rows),
        "windows": len(g),
        "positive": int(sum(y)),
        "files": len({k[0] for k in g}),
    }
    return model, info


def load(r, limit=180):
    path = Path(r["path"])
    if not path.exists():
        path = F.DATA / r["path"].split("/data/")[-1]
    with sf.SoundFile(path) as f:
        n = f.samplerate
        duration = len(f) / n
        x = f.read(int(n * limit), dtype="float32", always_2d=True).mean(1)
    return soxr.resample(x, n, SR), duration


def init():
    global ANALYZER
    from birdnetlib.analyzer import Analyzer

    ANALYZER = Analyzer()


def encode(r):
    x, duration = load(r)
    sha = hashlib.sha256(x.tobytes()).hexdigest()
    start = list(range(0, len(x) - WINDOW + 1, WINDOW // 2))
    if not start or start[-1] + WINDOW < len(x):
        start.append(max(0, len(x) - WINDOW))
    chunks = np.stack(
        [np.pad(x[k : k + WINDOW], (0, max(0, k + WINDOW - len(x)))) for k in start]
    )
    energy = 10 * np.log10(np.mean(chunks**2, 1) + 1e-12)
    emb = np.stack([ANALYZER._return_embeddings(z[None, :])[0].copy() for z in chunks])
    return {
        "id": r["id"],
        "duration": duration,
        "sha": sha,
        "start": np.array(start) / SR,
        "energy": energy,
        "x": emb,
    }


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    model, training = head()
    print(training, flush=True)
    save(HERE / "training.json", training)
    (OUT / "model.pkl").write_bytes(pickle.dumps(model))
    records = list(F.corpus())
    print(len(records), flush=True)
    jobs = [r for r in records if not (OUT / f"{r['id']}.pkl").exists()]
    if not jobs:
        return
    with (
        F.Run("0213 Hooded Crow rattle", ["embeddings"]).stage("embeddings") as stage,
        ProcessPoolExecutor(5, initializer=init) as pool,
    ):
        for i, row in enumerate(pool.map(encode, jobs, chunksize=3), 1):
            (OUT / f"{row['id']}.pkl").write_bytes(pickle.dumps(row, protocol=5))
            if i % 15 == 0 or i == len(jobs):
                stage.update(i, len(jobs))


def read():
    model = pickle.loads((OUT / "model.pkl").read_bytes())
    seen = set()
    for r in F.corpus():
        q = pickle.loads((OUT / f"{r['id']}.pkl").read_bytes())
        if q["sha"] in seen:
            continue
        seen.add(q["sha"])
        strength = model.decision_function(q["x"])
        best = np.argmax(strength)
        yield (
            r
            | labels(r)
            | {
                "duration": q["duration"],
                "sha": q["sha"],
                "start": float(q["start"][best]),
                "score": float(strength[best]),
                "quiet": float(strength[q["energy"].argmin()]),
                "mean": float(strength.mean()),
                "energy": float(q["energy"].max()),
                "windows": len(strength),
            }
        )


if __name__ == "__main__":
    generate()
