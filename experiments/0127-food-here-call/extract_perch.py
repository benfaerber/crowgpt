"""Experiment 0127 step 2 (GPU/Perch 2.0): extract Perch 2.0 (1536-d) embeddings
for all clean clips in frozen labels.json (reusing 0126's perch.npz where
cached) plus Ben's kept field.db captures for Secondary S4.

Book GPU-CALENDAR.md before running (~2 GB VRAM, ~20-40 s):
    pipelines/representation/perch/.venv/bin/python \
        experiments/0127-food-here-call/extract_perch.py
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
import warnings
from collections import defaultdict
from pathlib import Path

os.environ.setdefault("TF_FORCE_GPU_ALLOW_GROWTH", "true")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

import librosa  # noqa: E402
import numpy as np  # noqa: E402

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
SRC_CACHE = DATA_DIR / "experiments" / "0126-video-summon-call"
OUT_DIR = DATA_DIR / "experiments" / "0127-food-here-call"
PERCH_0126 = SRC_CACHE / "perch.npz"
PERCH_OUT = OUT_DIR / "perch.npz"
FIELD_DB = REPO / "fieldserver" / "instance" / "field.db"
MEDIA_DIR = REPO / "fieldserver" / "instance" / "media"

os.environ.setdefault("KAGGLEHUB_CACHE", str(DATA_DIR / "models"))
sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

SR = 32000
WINDOW = 5 * SR
BATCH = 32
MAX_BG = 6


def _load_kept_captures() -> list[tuple[int, str, list[tuple[float, float]]]]:
    if not FIELD_DB.exists():
        return []
    con = sqlite3.connect(f"file:{FIELD_DB}?mode=ro", uri=True)
    # Check captures + detections tables
    rows = con.execute("SELECT id, duration_sec FROM captures WHERE keep = 1 ORDER BY id").fetchall()
    out = []
    for cid, dur in rows:
        # Resolve audio path via media_assets or media dir
        mpath = None
        try:
            a_row = con.execute(
                "SELECT storage_ref FROM media_assets WHERE capture_id = ? LIMIT 1",
                (cid,),
            ).fetchone()
            if a_row and a_row[0]:
                cand = MEDIA_DIR / a_row[0]
                if cand.exists():
                    mpath = str(cand)
        except Exception:
            pass
        if mpath is None:
            for ext in ("wav", "flac", "m4a", "mp3", "webm", "ogg"):
                cands = list(MEDIA_DIR.glob(f"*{cid}*.{ext}"))
                if cands:
                    mpath = str(cands[0])
                    break
        if mpath is None:
            continue
        # Get crow detection spans if available
        spans = []
        try:
            drows = con.execute(
                "SELECT start_sec, end_sec FROM detections WHERE capture_id = ? AND lower(species) LIKE '%crow%' AND confidence >= 0.25 ORDER BY start_sec",
                (cid,),
            ).fetchall()
            spans = [(float(s), float(e)) for s, e in drows]
        except Exception:
            pass
        if not spans and dur:
            spans = [(float(t), float(min(dur, t + 3.0))) for t in range(0, max(3, int(dur) - 2), 3)][:15]
        out.append((cid, mpath, spans[:20]))
    con.close()
    return out


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {m["key"]: m for m in json.loads((SRC_CACHE / "manifest.json").read_text())}
    audio = {r["key"]: r for r in json.loads((SRC_CACHE / "audio_records.json").read_text())}
    labels = json.loads((HERE / "labels.json").read_text())

    done: dict[str, np.ndarray] = {}
    if PERCH_0126.exists():
        npz = np.load(PERCH_0126)
        for sid, emb in zip(npz["ids"].tolist(), npz["embeddings"]):
            done[sid] = emb.astype(np.float32)
    if PERCH_OUT.exists():
        npz = np.load(PERCH_OUT)
        for sid, emb in zip(npz["ids"].tolist(), npz["embeddings"]):
            done[sid] = emb.astype(np.float32)

    clean_keys = sorted(k for k, v in labels.items() if v.get("clean_clip") and k in audio)
    todo = []
    for k in clean_keys:
        path = manifest[k]["audio"]
        rec = audio[k]
        t_call = float(rec["t_call"])
        sid = f"{k}:focal"
        if sid not in done:
            todo.append((sid, path, max(0.0, t_call - 2.5), t_call + 2.5))
        # Also embed all Corvus windows (up to 8) for clip-level mean comparison with archive
        wins = rec.get("windows") or []
        if len(wins) > 8:
            idxs = np.linspace(0, len(wins) - 1, 8, dtype=int).tolist()
            wins = [wins[i] for i in idxs]
        for wi, w in enumerate(wins):
            sid_w = f"{k}:w:{wi}"
            if sid_w not in done:
                todo.append((sid_w, path, float(w["start_s"]), float(w["end_s"])))
        bgs = rec.get("bg_windows") or []
        if len(bgs) > MAX_BG:
            idxs = np.linspace(0, len(bgs) - 1, MAX_BG, dtype=int).tolist()
            bgs = [bgs[i] for i in idxs]
        for bi, w in enumerate(bgs):
            sid_b = f"{k}:bg:{bi}"
            if sid_b not in done:
                todo.append((sid_b, path, float(w["start_s"]), float(w["end_s"])))

    # Add Ben's kept field captures for S4
    kept = _load_kept_captures()
    for cid, mpath, spans in kept:
        for si, (st_s, en_s) in enumerate(spans):
            sid = f"cap:{cid}:w:{si}"
            if sid not in done:
                todo.append((sid, mpath, st_s, en_s))

    print(f"Clean clips: {len(clean_keys)}, kept captures: {len(kept)}, new windows to embed: {len(todo)}")
    if todo:
        from perch_hoplite.zoo import model_configs

        run = Run("0127 Perch 2.0 food-call embedding extraction", ["embed"])
        model = model_configs.load_model_by_name("perch_v2")
        by_file = defaultdict(list)
        for item in todo:
            by_file[item[1]].append(item)

        finished = 0
        with run.stage("embed") as st:
            st.update(0, len(todo))
            for path, items in by_file.items():
                try:
                    y, _ = librosa.load(path, sr=SR, mono=True, duration=185.0)
                except Exception:
                    finished += len(items)
                    continue
                for i in range(0, len(items), BATCH):
                    chunk = items[i : i + BATCH]
                    batch = np.zeros((BATCH, WINDOW), dtype=np.float32)
                    for j, (_, _, st_s, en_s) in enumerate(chunk):
                        centre = int(((st_s + en_s) / 2.0) * SR)
                        lo = centre - WINDOW // 2
                        src_lo, src_hi = max(0, lo), min(len(y), lo + WINDOW)
                        if src_hi > src_lo:
                            batch[j, src_lo - lo : src_hi - lo] = y[src_lo:src_hi]
                    embs = np.asarray(model.batch_embed(batch).embeddings, dtype=np.float32).reshape(BATCH, -1)
                    for (sid, _, _, _), emb in zip(chunk, embs):
                        if np.isfinite(emb).all():
                            done[sid] = emb.astype(np.float32)
                    finished += len(chunk)
                st.update(finished, len(todo))
        run.note(f"Embedded {len(todo)} windows for 0127")

    # Save ONLY keys needed for 0127 (compact!)
    keep_prefixes = {f"{k}:" for k in clean_keys} | {"cap:"}
    out_ids = sorted(sid for sid in done if any(sid.startswith(p) for p in keep_prefixes))
    np.savez_compressed(
        PERCH_OUT,
        ids=np.array(out_ids),
        embeddings=np.stack([done[sid].astype(np.float16) for sid in out_ids]),
    )
    print(f"Saved -> {PERCH_OUT} ({len(out_ids)} vectors)")


if __name__ == "__main__":
    main()
