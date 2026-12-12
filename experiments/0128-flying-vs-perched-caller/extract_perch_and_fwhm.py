"""Experiment 0128 step 3 (CPU FWHM + GPU Perch 2.0):
1. Compute SNR-invariant caw_fwhm_s on all clean video clips in frozen labels.json
   (plus within-clip pre/post transition caw_dur_s / caw_fwhm_s / f0 for mixed_transition clips).
2. Extract missing Perch 2.0 (1536-d) focal + crow-free BG embeddings for all
   clean video clips in frozen labels.json (reusing 0126/0127 caches).

Book GPU-CALENDAR.md before running (~2 GB VRAM, ~25 s):
    pipelines/representation/perch/.venv/bin/python \
        experiments/0128-flying-vs-perched-caller/extract_perch_and_fwhm.py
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
from scipy.signal import butter, filtfilt  # noqa: E402

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE_126 = DATA_DIR / "experiments" / "0126-video-summon-call"
CACHE_127 = DATA_DIR / "experiments" / "0127-food-here-call"
OUT_DIR = DATA_DIR / "experiments" / "0128-flying-vs-perched"
PERCH_OUT = OUT_DIR / "video_perch.npz"
FWHM_OUT = OUT_DIR / "video_fwhm.json"

os.environ.setdefault("KAGGLEHUB_CACHE", str(DATA_DIR / "models"))
sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

SR = 32000
WINDOW = 5 * SR
BATCH = 32
MAX_BG = 6


def _caw_fwhm(y22: np.ndarray, sr: int, onset: float, offset: float) -> float:
    pad = 0.08
    i0 = max(0, int(round((onset - pad) * sr)))
    i1 = min(len(y22), int(round((offset + pad) * sr)))
    seg = y22[i0:i1]
    if len(seg) < int(0.08 * sr):
        return float(offset - onset)
    b, a = butter(4, [700.0 / (sr / 2), 4500.0 / (sr / 2)], btype="band")
    yf = filtfilt(b, a, seg).astype(np.float32)
    hop = max(1, int(round(0.005 * sr)))
    env = librosa.feature.rms(y=yf, frame_length=hop * 2, hop_length=hop)[0]
    env_sr = sr / hop
    c0 = max(0, int(round((onset - i0 / sr) * env_sr)))
    c1 = min(len(env), int(round((offset - i0 / sr) * env_sr)))
    if c1 <= c0:
        return float(offset - onset)
    pk_rel = c0 + int(np.argmax(env[c0:c1]))
    pk_val = float(env[pk_rel])
    floor = float(np.percentile(env, 10))
    half = floor + 0.50 * (pk_val - floor)
    l_idx, r_idx = pk_rel, pk_rel
    while l_idx > 0 and env[l_idx] > half:
        l_idx -= 1
    while r_idx < len(env) - 1 and env[r_idx] > half:
        r_idx += 1
    return round(float((r_idx - l_idx) / env_sr), 4)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    run = Run("0128 — video FWHM + Perch 2.0 extraction", stages=["fwhm", "perch"])

    manifest = {m["key"]: m for m in json.loads((CACHE_126 / "manifest.json").read_text())}
    audio = {r["key"]: r for r in json.loads((CACHE_126 / "audio_records.json").read_text())}
    labels = json.loads((HERE / "labels.json").read_text())

    clean_keys = sorted(k for k, v in labels.items() if v.get("clean_clip") and k in audio)

    # 1. Compute FWHM for focal & all caws of each clean video clip
    fwhm_map = {}
    with run.stage("fwhm") as st:
        st.update(0, total=len(clean_keys), extra="computing FWHM")
        for idx, k in enumerate(clean_keys, start=1):
            rec = audio[k]
            apath = manifest[k]["audio"]
            try:
                y22, _ = librosa.load(apath, sr=22050, mono=True, duration=120.0)
            except Exception:
                continue
            fw = rec["focal_window"]
            fw_st, fw_en = float(fw["start_s"]), float(fw["end_s"])
            caws = rec.get("caws") or []
            focal_caws = [c for c in caws if c["onset"] >= fw_st - 0.1 and c["offset"] <= fw_en + 0.1]
            use_c = focal_caws if focal_caws else caws
            all_fwhms = [_caw_fwhm(y22, 22050, float(c["onset"]), float(c["offset"])) for c in caws]
            use_fwhms = [_caw_fwhm(y22, 22050, float(c["onset"]), float(c["offset"])) for c in use_c]
            use_durs = [float(c["dur"]) for c in use_c]

            # Transition split if mixed_transition with transition_t_s
            trans_info = None
            lab = labels[k]
            if lab.get("caller_locomotion") == "mixed_transition" and lab.get("transition_t_s") is not None:
                tt = float(lab["transition_t_s"])
                pre_c = [(float(c["dur"]), f) for c, f in zip(caws, all_fwhms) if float(c["offset"]) <= tt - 0.2]
                post_c = [(float(c["dur"]), f) for c, f in zip(caws, all_fwhms) if float(c["onset"]) >= tt + 0.2]
                if pre_c and post_c:
                    trans_info = {
                        "transition_t_s": tt,
                        "n_pre": len(pre_c),
                        "n_post": len(post_c),
                        "pre_dur_med": round(float(np.median([x[0] for x in pre_c])), 4),
                        "post_dur_med": round(float(np.median([x[0] for x in post_c])), 4),
                        "pre_fwhm_med": round(float(np.median([x[1] for x in pre_c])), 4),
                        "post_fwhm_med": round(float(np.median([x[1] for x in post_c])), 4),
                        "notes": lab.get("notes", ""),
                    }

            fwhm_map[k] = {
                "caw_dur_med_s": round(float(np.median(use_durs)), 4) if use_durs else 0.0,
                "caw_dur_mean_s": round(float(np.mean(use_durs)), 4) if use_durs else 0.0,
                "caw_fwhm_med_s": round(float(np.median(use_fwhms)), 4) if use_fwhms else 0.0,
                "caw_fwhm_mean_s": round(float(np.mean(use_fwhms)), 4) if use_fwhms else 0.0,
                "n_focal_caws": len(use_c),
                "transition": trans_info,
            }
            if idx % 20 == 0 or idx == len(clean_keys):
                st.update(idx, total=len(clean_keys), extra="computed")
        FWHM_OUT.write_text(json.dumps(fwhm_map, indent=2) + "\n")

    # 2. Load cached Perch 2.0 vectors from 0126 + 0127 and embed any missing
    done: dict[str, np.ndarray] = {}
    for pth in (CACHE_126 / "perch.npz", CACHE_127 / "perch.npz", PERCH_OUT):
        if pth.exists():
            npz = np.load(pth)
            for sid, emb in zip(npz["ids"].tolist(), npz["embeddings"]):
                done[sid] = emb.astype(np.float32)

    todo = []
    for k in clean_keys:
        path = manifest[k]["audio"]
        rec = audio[k]
        t_call = float(rec["t_call"])
        if f"{k}:focal" not in done:
            todo.append((f"{k}:focal", path, max(0.0, t_call - 2.5), t_call + 2.5))
        bgs = rec.get("bg_windows") or []
        if len(bgs) > MAX_BG:
            idxs = np.linspace(0, len(bgs) - 1, MAX_BG, dtype=int).tolist()
            bgs = [bgs[i] for i in idxs]
        for bi, w in enumerate(bgs):
            sid = f"{k}:bg:{bi}"
            if sid not in done:
                todo.append((sid, path, float(w["start_s"]), float(w["end_s"])))

    with run.stage("perch") as st:
        st.update(0, total=max(1, len(todo)), extra=f"{len(todo)} missing windows")
        if todo:
            from perch_hoplite.zoo import model_configs

            model = model_configs.load_model_by_name("perch_v2")
            by_file = defaultdict(list)
            for item in todo:
                by_file[item[1]].append(item)
            finished = 0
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
                st.update(finished, total=len(todo), extra="embedding")
        else:
            st.update(1, total=1, extra="all cached")

        keep_p = {f"{k}:" for k in clean_keys}
        out_ids = sorted(sid for sid in done if any(sid.startswith(p) for p in keep_p))
        np.savez_compressed(
            PERCH_OUT,
            ids=np.array(out_ids),
            embeddings=np.stack([done[sid].astype(np.float16) for sid in out_ids]),
        )
    run.note(f"FWHM + {len(out_ids)} Perch vectors saved for {len(clean_keys)} clean clips")
    print(f"Saved {len(fwhm_map)} FWHM records and {len(out_ids)} Perch vectors")


if __name__ == "__main__":
    main()
