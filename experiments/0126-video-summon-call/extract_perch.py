"""Experiment 0126 step 4 (GPU/Perch 2.0): extract Perch 2.0 (1536-d) embeddings
for the focal call (5 s window centered on t_call) and crow-free background
windows (up to 6 per clip) across all visually verified clips in frozen
labels.json (and optionally all camera-stable low-crowd clips for S3).

Book GPU-CALENDAR.md before running (~2 GB VRAM, ~20-45 s):
    pipelines/representation/perch/.venv/bin/python \
        experiments/0126-video-summon-call/extract_perch.py --all-stable
"""

from __future__ import annotations

import argparse
import json
import os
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
CACHE = DATA_DIR / "experiments" / "0126-video-summon-call"
PERCH_OUT = CACHE / "perch.npz"
os.environ.setdefault("KAGGLEHUB_CACHE", str(DATA_DIR / "models"))
sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

SR = 32000
WINDOW = 5 * SR
BATCH = 32
MAX_BG = 6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all-stable", action="store_true", help="Also embed all camera-stable low-crowd clips for S3")
    args = ap.parse_args()

    manifest = {m["key"]: m for m in json.loads((CACHE / "manifest.json").read_text())}
    audio = {r["key"]: r for r in json.loads((CACHE / "audio_records.json").read_text())}
    target_keys = set()

    labels_path = HERE / "labels.json"
    if labels_path.exists():
        labels = json.loads(labels_path.read_text())
        for k, v in labels.items():
            if v.get("clean_clip") and k in audio:
                target_keys.add(k)

    if args.all_stable:
        vision = json.loads((CACHE / "vision_tracks.json").read_text())
        for v in vision:
            k = v["key"]
            if v.get("ok") and v["summary"].get("stable_post") and k in audio:
                if audio[k].get("focal_low_crowd") and not audio[k].get("has_raptor"):
                    target_keys.add(k)

    keys = sorted(target_keys)
    print(f"Clips queued for Perch 2.0: {len(keys)}")

    done: dict[str, np.ndarray] = {}
    if PERCH_OUT.exists():
        npz = np.load(PERCH_OUT)
        for sid, emb in zip(npz["ids"].tolist(), npz["embeddings"]):
            done[sid] = emb.astype(np.float32)

    todo = []
    for k in keys:
        path = manifest[k]["audio"]
        rec = audio[k]
        t_call = float(rec["t_call"])
        # Focal 5s window centered on t_call
        sid = f"{k}:focal"
        if sid not in done:
            todo.append((sid, path, max(0.0, t_call - 2.5), t_call + 2.5))
        # Also focal 3s window center
        fw = rec["focal_window"]
        sid_w = f"{k}:fw"
        if sid_w not in done:
            todo.append((sid_w, path, float(fw["start_s"]), float(fw["end_s"])))
        # Background windows
        bgs = rec.get("bg_windows") or []
        if len(bgs) > MAX_BG:
            idxs = np.linspace(0, len(bgs) - 1, MAX_BG, dtype=int).tolist()
            bgs = [bgs[i] for i in idxs]
        for bi, w in enumerate(bgs):
            sid_b = f"{k}:bg:{bi}"
            if sid_b not in done:
                todo.append((sid_b, path, float(w["start_s"]), float(w["end_s"])))

    print(f"Windows to embed with Perch 2.0: {len(todo)} (already cached: {len(done)})")
    if todo:
        from perch_hoplite.zoo import model_configs

        run = Run("0126 Perch 2.0 embedding extraction", ["embed"])
        model = model_configs.load_model_by_name("perch_v2")
        by_file = defaultdict(list)
        for item in todo:
            by_file[item[1]].append(item)

        finished = 0
        with run.stage("embed") as st:
            st.update(0, len(todo))
            for path, items in by_file.items():
                try:
                    y, _ = librosa.load(path, sr=SR, mono=True, duration=125.0)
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

        np.savez_compressed(
            PERCH_OUT,
            ids=np.array(list(done.keys())),
            embeddings=np.stack([v.astype(np.float16) for v in done.values()]),
        )
        run.note(f"Embedded {len(todo)} windows ({len(done)} total) across {len(keys)} clips")
    print(f"Saved -> {PERCH_OUT} ({len(done)} vectors)")


if __name__ == "__main__":
    main()
