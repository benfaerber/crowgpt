"""Experiment 0126 step 3: select candidate arrival, matched stationary, and
candidate departure clips, shuffle into opaque blind IDs, and render 4x4
timestamped contact sheets around t_call (blind to audio features, scores,
bird counts, and titles).

Usage:
    analyzer/photo/.venv/bin/python \
        experiments/0126-video-summon-call/make_sheets.py
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import io
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0126-video-summon-call"
SHEETS_DIR = OUT_DIR / "sheets"

MAX_ARRIVAL = 60
MAX_STATIONARY = 60
MAX_DEPARTURE = 25
CAP_PER_UPLOADER = 2


def _render_sheet(task: tuple[str, str, float, float, str]) -> tuple[str, bool]:
    blind_id, video_path, t_call, dur_s, out_png = task
    t0 = max(0.0, t_call - 4.0)
    t1 = min(dur_s - 0.2, t_call + 14.0)
    if t1 - t0 < 4.0:
        t0 = 0.0
        t1 = max(4.0, min(dur_s - 0.2, 18.0))
    times = np.linspace(t0, t1, 16).tolist()
    call_idx = int(np.argmin([abs(t - t_call) for t in times]))

    tw, th = 320, 200
    tiles = []
    for ti, ts in enumerate(times):
        cmd = [
            "ffmpeg", "-v", "error",
            "-ss", f"{ts:.2f}",
            "-i", video_path,
            "-frames:v", "1",
            "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:black",
            "-f", "image2pipe",
            "-vcodec", "mjpeg",
            "-q:v", "4",
            "-",
        ]
        try:
            raw = subprocess.check_output(cmd, stderr=subprocess.DEVNULL)
            im = Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception:
            im = Image.new("RGB", (tw, th), (25, 25, 25))
        draw = ImageDraw.Draw(im)
        label = f"{ts:4.1f}s"
        if ti == call_idx:
            label += " [CALL]"
            draw.rectangle([0, 0, tw - 1, th - 1], outline=(255, 60, 60), width=4)
            draw.rectangle([4, 4, 125, 24], fill=(200, 30, 30))
        else:
            draw.rectangle([4, 4, 66, 24], fill=(0, 0, 0))
        draw.text((8, 8), label, fill=(255, 255, 255))
        tiles.append(im)

    sheet = Image.new("RGB", (tw * 4, th * 4 + 28), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), f"{blind_id}   |   focal call at {t_call:.1f}s   |   clip dur {dur_s:.1f}s", fill=(235, 235, 235))
    for i, tile in enumerate(tiles):
        r, c = divmod(i, 4)
        sheet.paste(tile, (c * tw, 28 + r * th))
    sheet.save(out_png, optimize=True)
    return blind_id, True


def main():
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {m["key"]: m for m in json.loads((OUT_DIR / "manifest.json").read_text())}
    audio = {r["key"]: r for r in json.loads((OUT_DIR / "audio_records.json").read_text())}
    vision = {r["key"]: r for r in json.loads((OUT_DIR / "vision_tracks.json").read_text()) if r.get("ok")}

    eligible = []
    for k, v in vision.items():
        a = audio.get(k)
        if not a:
            continue
        if not a.get("focal_low_crowd") or a.get("has_raptor"):
            continue
        s = v["summary"]
        if not s.get("stable_post"):
            continue
        eligible.append((k, a, s))

    print(f"Eligible low-crowd non-raptor stable clips: {len(eligible)}")

    # 1. Candidate arrival pool: delta_n_birds >= 1, ranked by visual arrival strength
    arr_pool = [
        x for x in eligible
        if x[2]["delta_n_birds"] >= 1.0 and x[2]["post_max_birds"] >= 2
    ]
    # Also include 0 -> 1+ arrivals if fewer than MAX_ARRIVAL
    arr_zero = [
        x for x in eligible
        if x[2]["delta_n_birds"] >= 1.0 and x[2]["pre_med_birds"] == 0 and x[2]["post_max_birds"] == 1
    ]
    arr_pool.sort(key=lambda x: (x[2]["delta_n_birds"], x[2]["delta_mean_birds"], x[2]["post_new_birds"], x[0]), reverse=True)
    arr_zero.sort(key=lambda x: (x[2]["delta_mean_birds"], x[2]["post_new_birds"], x[0]), reverse=True)

    selected = []
    selected_keys = set()
    up_cnt_arr = defaultdict(int)
    for k, a, s in arr_pool + arr_zero:
        if len(selected) >= MAX_ARRIVAL:
            break
        if up_cnt_arr[a["uploader"]] >= CAP_PER_UPLOADER:
            continue
        up_cnt_arr[a["uploader"]] += 1
        selected.append(("arrival_cand", k, a, s))
        selected_keys.add(k)

    # 2. Candidate stationary controls: delta_n_birds <= 0, pre_med_birds >= 1 (bird visible, no arrival), stable
    stat_pool = [
        x for x in eligible
        if x[0] not in selected_keys
        and x[2]["delta_n_birds"] <= 0.0
        and x[2]["delta_mean_birds"] >= -0.35
        and x[2]["pre_med_birds"] >= 1.0
        and x[2]["post_min_birds"] >= 1
        and x[2]["post_new_birds"] <= 2
    ]
    # Prefer lowest camera motion and bird count closest to 1
    stat_pool.sort(key=lambda x: (abs(x[2]["pre_med_birds"] - 1.0), x[2]["post_new_birds"], x[2]["max_bg_diff_post"], x[0]))
    up_cnt_stat = defaultdict(int)
    n_stat = 0
    for k, a, s in stat_pool:
        if n_stat >= MAX_STATIONARY:
            break
        if up_cnt_stat[a["uploader"]] >= CAP_PER_UPLOADER:
            continue
        up_cnt_stat[a["uploader"]] += 1
        selected.append(("stationary_cand", k, a, s))
        selected_keys.add(k)
        n_stat += 1

    # 3. Candidate departure clips: pre_med_birds >= 1, post_min_birds == 0, delta_mean_birds <= -0.5
    dep_pool = [
        x for x in eligible
        if x[0] not in selected_keys
        and x[2]["pre_med_birds"] >= 1.0
        and x[2]["post_min_birds"] == 0
        and x[2]["delta_mean_birds"] <= -0.5
    ]
    dep_pool.sort(key=lambda x: (x[2]["delta_mean_birds"], x[2]["max_bg_diff_post"], x[0]))
    up_cnt_dep = defaultdict(int)
    n_dep = 0
    for k, a, s in dep_pool:
        if n_dep >= MAX_DEPARTURE:
            break
        if up_cnt_dep[a["uploader"]] >= CAP_PER_UPLOADER:
            continue
        up_cnt_dep[a["uploader"]] += 1
        selected.append(("departure_cand", k, a, s))
        selected_keys.add(k)
        n_dep += 1

    rng = random.Random(42)
    rng.shuffle(selected)

    blind_index = []
    tasks = []
    for idx, (bucket, k, a, s) in enumerate(selected, start=1):
        bid = f"B{idx:03d}"
        out_png = str(SHEETS_DIR / f"{bid}.png")
        blind_index.append({
            "blind_id": bid,
            "key": k,
            "uploader": a["uploader"],
            "auto_bucket": bucket,
            "t_call": a["t_call"],
            "duration_s": a["duration_s"],
            "sheet": out_png,
        })
        tasks.append((bid, manifest[k]["video"], float(a["t_call"]), float(a["duration_s"]), out_png))

    (OUT_DIR / "blind_index.json").write_text(json.dumps(blind_index, indent=2) + "\n")
    print(f"Selected {len(blind_index)} blind sheets (arr={sum(1 for x in selected if x[0]=='arrival_cand')}, stat={n_stat}, dep={n_dep})")

    with ProcessPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(_render_sheet, t) for t in tasks]
        ok = sum(1 for fut in as_completed(futs) if fut.result()[1])
    print(f"Rendered {ok}/{len(tasks)} contact sheets to {SHEETS_DIR}")


if __name__ == "__main__":
    main()
