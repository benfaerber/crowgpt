"""Experiment 0126 step 2 (CPU): 1 fps Faster R-CNN bird/person detection,
localized crow motion tracking, and camera-stability/cut measurement on all
usable Corvus video clips from Step 1.

Usage:
    analyzer/photo/.venv/bin/python \
        experiments/0126-video-summon-call/vision_scan.py \
        --workers 8 --threads 4
"""

from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from PIL import Image

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0126-video-summon-call"

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

MAX_VIDEO_S = 60
FPS = 1.0
MAX_SIDE = 512
CUT_BG_DIFF = 0.14

_MODEL = None
_BIRD_ID = None
_PERSON_ID = None


def _init_worker(threads: int):
    global _MODEL, _BIRD_ID, _PERSON_ID
    import torch
    from torchvision.models.detection import (
        FasterRCNN_MobileNet_V3_Large_FPN_Weights,
        fasterrcnn_mobilenet_v3_large_fpn,
    )

    torch.set_num_threads(threads)
    w = FasterRCNN_MobileNet_V3_Large_FPN_Weights.DEFAULT
    _MODEL = fasterrcnn_mobilenet_v3_large_fpn(
        weights=w,
        box_score_thresh=0.25,
        min_size=512,
        max_size=640,
    ).eval()
    cats = w.meta["categories"]
    _BIRD_ID = cats.index("bird")
    _PERSON_ID = cats.index("person")


def _extract_frames(video_path: str, max_s: int = MAX_VIDEO_S) -> list[Image.Image]:
    vf = f"fps={FPS},scale='if(gte(iw,ih),min({MAX_SIDE},iw),-2)':'if(gte(iw,ih),-2,min({MAX_SIDE},ih))'"
    cmd = [
        "ffmpeg", "-v", "error",
        "-i", video_path,
        "-t", str(max_s),
        "-vf", vf,
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-q:v", "4",
        "-",
    ]
    try:
        raw = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
    except Exception:
        return []
    frames = []
    parts = raw.split(b"\xff\xd8")[1:]
    for part in parts:
        try:
            im = Image.open(io.BytesIO(b"\xff\xd8" + part)).convert("RGB")
            frames.append(im)
        except Exception:
            continue
    return frames


def _iou(a: list[float], b: list[float]) -> float:
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    iw = max(0.0, x2 - x1)
    ih = max(0.0, y2 - y1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    aa = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    ba = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    return inter / max(aa + ba - inter, 1e-8)


def _track_one(task: tuple[str, str, float, float]) -> dict:
    import torch
    from torchvision.transforms.functional import to_tensor

    key, video_path, t_call, dur_s = task
    frames = _extract_frames(video_path)
    if len(frames) < 6:
        return {"key": key, "ok": False, "error": f"too few frames ({len(frames)})"}

    w_px, h_px = frames[0].size
    # Batch inference in chunks of 16 to keep memory bounded
    all_outs = []
    with torch.no_grad():
        for i in range(0, len(frames), 4):
            batch = [to_tensor(im) for im in frames[i : i + 4]]
            all_outs.extend(_MODEL(batch))

    # Downsampled grayscale arrays for fast background & bird-box pixel diffs
    gw, gh = 160, max(60, int(round(160 * h_px / max(w_px, 1))))
    grays = [np.asarray(im.resize((gw, gh)).convert("L"), dtype=np.float32) / 255.0 for im in frames]

    per_frame = []
    prev_boxes_30: list[list[float]] = []

    for idx, (out, g) in enumerate(zip(all_outs, grays)):
        labels = out["labels"].tolist()
        scores = out["scores"].tolist()
        boxes = out["boxes"].tolist()

        birds_30 = []
        birds_40 = []
        n_birds_55 = 0
        n_persons = 0
        for lab, sc, bx in zip(labels, scores, boxes):
            if lab == _BIRD_ID and sc >= 0.30:
                nb = [
                    round(bx[0] / w_px, 4),
                    round(bx[1] / h_px, 4),
                    round(bx[2] / w_px, 4),
                    round(bx[3] / h_px, 4),
                    round(sc, 3),
                ]
                birds_30.append(nb)
                if sc >= 0.40:
                    birds_40.append(nb)
                if sc >= 0.55:
                    n_birds_55 += 1
            elif lab == _PERSON_ID and sc >= 0.45:
                n_persons += 1

        bird_area = sum(max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1]) for b in birds_40)

        if idx == 0:
            bg_diff = 0.0
            bird_pix_diff = 0.0
            new_birds = 0
            box_vel = 0.0
        else:
            diff = np.abs(g - grays[idx - 1])
            mask = np.zeros((gh, gw), dtype=bool)
            for b in birds_30 + prev_boxes_30:
                x1 = max(0, int(b[0] * gw))
                y1 = max(0, int(b[1] * gh))
                x2 = min(gw, int(np.ceil(b[2] * gw)))
                y2 = min(gh, int(np.ceil(b[3] * gh)))
                mask[y1:y2, x1:x2] = True
            bg_vals = diff[~mask]
            bg_diff = float(np.median(bg_vals)) if bg_vals.size >= 32 else float(np.median(diff))
            bird_vals = diff[mask]
            bird_pix_diff = float(np.mean(bird_vals) - bg_diff) if bird_vals.size >= 16 else 0.0

            new_birds = 0
            vels = []
            for b in birds_40:
                best_iou = 0.0
                best_prev = None
                for pb in prev_boxes_30:
                    v = _iou(b, pb)
                    if v > best_iou:
                        best_iou = v
                        best_prev = pb
                if best_iou < 0.15:
                    new_birds += 1
                elif best_prev is not None:
                    cx1, cy1 = 0.5 * (b[0] + b[2]), 0.5 * (b[1] + b[3])
                    cx0, cy0 = 0.5 * (best_prev[0] + best_prev[2]), 0.5 * (best_prev[1] + best_prev[3])
                    vels.append(float(np.hypot(cx1 - cx0, cy1 - cy0)))
            box_vel = float(np.mean(vels)) if vels else 0.0

        crow_motion = round(box_vel + max(0.0, bird_pix_diff), 4)
        per_frame.append({
            "t": idx,
            "n_birds": len(birds_40),
            "n_birds_hi": n_birds_55,
            "bird_area": round(bird_area, 4),
            "n_persons": n_persons,
            "new_birds": new_birds,
            "box_vel": round(box_vel, 4),
            "bird_pix_diff": round(bird_pix_diff, 4),
            "crow_motion": crow_motion,
            "bg_diff": round(bg_diff, 4),
            "is_cut": bool(bg_diff > CUT_BG_DIFF),
        })
        prev_boxes_30 = birds_30

    # Summary metrics around focal t_call
    n_f = len(per_frame)
    tc = int(round(t_call))
    pre = [f for f in per_frame if max(0, tc - 6) <= f["t"] <= min(n_f - 1, tc)]
    post = [f for f in per_frame if tc + 1 <= f["t"] <= min(n_f - 1, tc + 12)]
    around = [f for f in per_frame if max(0, tc - 4) <= f["t"] <= min(n_f - 1, tc + 10)]

    if not pre or not post:
        return {"key": key, "ok": False, "error": "focal call outside tracked frame span"}

    pre_nb = [f["n_birds"] for f in pre]
    post_nb = [f["n_birds"] for f in post]
    pre_med = float(np.median(pre_nb))
    pre_mean = float(np.mean(pre_nb))
    post_mean = float(np.mean(post_nb))
    post_max = int(max(post_nb))
    post_min = int(min(post_nb))
    max_bg_around = float(max(f["bg_diff"] for f in around)) if around else 1.0
    max_bg_post = float(max(f["bg_diff"] for f in post)) if post else 1.0
    n_cuts_around = sum(1 for f in around if f["is_cut"])

    summary = {
        "n_frames": n_f,
        "t_call_frame": tc,
        "pre_med_birds": pre_med,
        "pre_mean_birds": round(pre_mean, 3),
        "post_mean_birds": round(post_mean, 3),
        "post_max_birds": post_max,
        "post_min_birds": post_min,
        "delta_n_birds": round(post_max - pre_med, 2),
        "delta_mean_birds": round(post_mean - pre_mean, 3),
        "pre_new_birds": sum(f["new_birds"] for f in pre),
        "post_new_birds": sum(f["new_birds"] for f in post),
        "pre_crow_motion": round(float(np.mean([f["crow_motion"] for f in pre])), 4),
        "post_crow_motion": round(float(np.mean([f["crow_motion"] for f in post])), 4),
        "pre_bird_area": round(float(np.mean([f["bird_area"] for f in pre])), 4),
        "post_bird_area": round(float(np.mean([f["bird_area"] for f in post])), 4),
        "max_bg_diff_around": round(max_bg_around, 4),
        "max_bg_diff_post": round(max_bg_post, 4),
        "n_cuts_around": n_cuts_around,
        "stable_post": bool(max_bg_post <= CUT_BG_DIFF),
        "stable_around": bool(n_cuts_around == 0),
        "max_persons_around": int(max(f["n_persons"] for f in around)) if around else 0,
    }

    return {"key": key, "ok": True, "summary": summary, "frames": per_frame}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()

    manifest = {m["key"]: m for m in json.loads((OUT_DIR / "manifest.json").read_text())}
    audio_recs = json.loads((OUT_DIR / "audio_records.json").read_text())

    # Resume support if tracks already partially exist
    out_path = OUT_DIR / "vision_tracks.json"
    done_map = {}
    if out_path.exists():
        for row in json.loads(out_path.read_text()):
            done_map[row["key"]] = row

    tasks = []
    for r in audio_recs:
        k = r["key"]
        if k in done_map:
            continue
        m = manifest.get(k)
        if not m:
            continue
        tasks.append((k, m["video"], float(r["t_call"]), float(r["duration_s"])))

    run = Run("0126 — video summon call vision tracking", stages=["track", "save"])
    print(f"Tracking {len(tasks)} clips ({len(done_map)} already cached)")

    with run.stage("track") as st:
        st.update(0, total=len(tasks), extra="starting")
        ok_cnt = 0
        done_cnt = 0
        if tasks:
            with ProcessPoolExecutor(
                max_workers=args.workers,
                initializer=_init_worker,
                initargs=(args.threads,),
            ) as ex:
                futs = [ex.submit(_track_one, t) for t in tasks]
                for fut in as_completed(futs):
                    res = fut.result()
                    done_map[res["key"]] = res
                    done_cnt += 1
                    if res.get("ok"):
                        ok_cnt += 1
                    if done_cnt % 25 == 0 or done_cnt == len(tasks):
                        st.update(done_cnt, total=len(tasks), extra=f"{ok_cnt} ok")
                    if done_cnt % 200 == 0:
                        tmp_rows = [done_map[k] for k in sorted(done_map)]
                        out_path.write_text(json.dumps(tmp_rows) + "\n")

    rows = [done_map[k] for k in sorted(done_map)]
    with run.stage("save") as st:
        out_path.write_text(json.dumps(rows) + "\n")
        ok_rows = [r for r in rows if r.get("ok")]
        stable = [r for r in ok_rows if r["summary"]["stable_post"]]
        arr_cands = [r for r in stable if r["summary"]["delta_n_birds"] >= 1.0]
        stat_cands = [
            r for r in stable
            if r["summary"]["delta_n_birds"] <= 0.0 and r["summary"]["post_new_birds"] <= 1
        ]
        summary = {
            "total_tracked": len(rows),
            "ok": len(ok_rows),
            "stable_post": len(stable),
            "arrival_candidates_delta_ge_1": len(arr_cands),
            "stationary_candidates": len(stat_cands),
        }
        (OUT_DIR / "vision_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        st.update(1, total=1, extra=f"{len(ok_rows)} ok")
        print(json.dumps(summary, indent=2))

    run.note(f"Tracked {len(ok_rows)} clips; {len(arr_cands)} stable arrival candidates")


if __name__ == "__main__":
    main()
