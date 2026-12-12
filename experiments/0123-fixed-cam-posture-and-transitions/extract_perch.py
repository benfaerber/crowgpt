"""Experiment 0123 step 3 (GPU/Perch 2.0): extract Perch 2.0 (1536-d) embeddings over
all pure-Corvus windows AND crow-free background windows (up to 15 evenly spaced bg
windows per clip) for all clean visually confirmed clips in frozen labels.json.

Book GPU-CALENDAR.md before running (~2 GB VRAM, ~20-40 s):

    pipelines/representation/perch/.venv/bin/python \
        experiments/0123-fixed-cam-posture-and-transitions/extract_perch.py
"""

from __future__ import annotations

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
CACHE = DATA_DIR / "experiments" / "0123-fixed-cam-posture"
PERCH_OUT = CACHE / "perch.npz"
os.environ.setdefault("KAGGLEHUB_CACHE", str(DATA_DIR / "models"))
sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

SR = 32000
WINDOW = 5 * SR
BATCH = 32
MAX_BG_PER_CLIP = 15


def main():
    labels = json.loads((HERE / "labels.json").read_text())
    manifest = {m["key"]: m for m in json.loads((CACHE / "manifest.json").read_text())}
    records = {r["key"]: r for r in json.loads((CACHE / "records.json").read_text())}

    clean_keys = sorted(
        k for k, v in labels.items()
        if v.get("clean_wildlife") and v.get("fixed_cam") and k in records and records[k].get("ok")
    )
    print(f"Clean fixed-cam clips for Perch 2.0: {len(clean_keys)}")

    done: dict[str, np.ndarray] = {}
    if PERCH_OUT.exists():
        npz = np.load(PERCH_OUT)
        for sid, emb in zip(npz["ids"].tolist(), npz["embeddings"]):
            done[sid] = emb.astype(np.float32)

    todo = []
    for k in clean_keys:
        path = manifest[k]["audio"]
        rec = records[k]
        for wi, w in enumerate(rec.get("windows") or []):
            sid = f"{k}:w:{wi}"
            if sid not in done:
                todo.append((sid, path, float(w["start_s"]), float(w["end_s"])))
        bg_wins = rec.get("bg_windows") or []
        if len(bg_wins) > MAX_BG_PER_CLIP:
            idxs = np.linspace(0, len(bg_wins) - 1, MAX_BG_PER_CLIP, dtype=int).tolist()
            bg_wins = [bg_wins[i] for i in idxs]
        for bi, w in enumerate(bg_wins):
            sid = f"{k}:bg:{bi}"
            if sid not in done:
                todo.append((sid, path, float(w["start_s"]), float(w["end_s"])))

    print(f"Windows to embed with Perch 2.0: {len(todo)} (already cached: {len(done)})")
    if todo:
        from perch_hoplite.zoo import model_configs

        run = Run("0123 Perch 2.0 embedding extraction", ["embed"])
        model = model_configs.load_model_by_name("perch_v2")
        by_file = defaultdict(list)
        for item in todo:
            by_file[item[1]].append(item)

        finished = 0
        with run.stage("embed") as st:
            st.update(0, len(todo))
            for path, items in by_file.items():
                y, _ = librosa.load(path, sr=SR, mono=True, duration=305.0)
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
        run.note(f"Embedded {len(todo)} windows ({len(done)} total) across {len(clean_keys)} clips")
    print(f"Saved -> {PERCH_OUT} ({len(done)} vectors)")


if __name__ == "__main__":
    main()
