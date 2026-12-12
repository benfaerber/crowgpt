"""Experiment 0128 step 2: select up to 70 candidate flying-crow and 70 matched
candidate perched-crow video clips from 0126's cached usable Corvus clips
(excluding raptors, begging text, and exact audio duplicates), shuffle into
opaque blind IDs (L001..L140), and render 4x4 timestamped contact sheets
strictly blind to titles, motion metrics, audio features, and buckets.

Usage:
    analyzer/photo/.venv/bin/python \
        experiments/0128-flying-vs-perched-caller/make_sheets.py
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import random
import re
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
SRC_CACHE = DATA_DIR / "experiments" / "0126-video-summon-call"
OUT_DIR = DATA_DIR / "experiments" / "0128-flying-vs-perched"
SHEETS_DIR = OUT_DIR / "sheets"

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

FLY_RE = re.compile(
    r"\b(fly|flying|flew|flight|flyby|flyover|overhead|sky|soar|soaring|swoop|swooping|"
    r"circling|wing|wings|airborne|takeoff|take off|commute|heading.*roost|migration|swirl|swirling)\b",
    re.I,
)
PERCH_RE = re.compile(
    r"\b(perch|perched|sitting|sat|standing|branch|wire|fence|railing|bench|balcony|"
    r"porch|ledge|tree|roof|post|pole|ground|grass|lawn|patio|table|window|windowsill|curb)\b",
    re.I,
)
BEG_RE = re.compile(
    r"\b(baby|babies|fledg\w*|juvenile|chick|chicks|nestling|young|beg|begging|begs|junior)\b",
    re.I,
)
RAP_RE = re.compile(
    r"\b(hawk|hawks|owl|owls|eagle|eagles|falcon|falcons|osprey|kestrel|predator|mob|mobbing|mobbed)\b",
    re.I,
)

MAX_PER_BUCKET = 70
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


def _get_title(video_path: str) -> str:
    pj = Path(video_path).parent / "post.json"
    if not pj.exists():
        return ""
    try:
        j = json.loads(pj.read_text())
        return (j.get("title") or j.get("caption") or "").strip()
    except Exception:
        return ""


def _prior_visual_hints() -> tuple[set[str], set[str]]:
    """Use ONLY blind visual notes from 0126/0127 (strictly blind to audio) as
    candidate nomination hints — every selected sheet will still be re-coded
    fresh & blind for caller_locomotion at [CALL]."""
    fly_keys, perch_keys = set(), set()
    for exp in ("0126-video-summon-call", "0127-food-here-call"):
        lp = REPO / "experiments" / exp / "labels.json"
        if not lp.exists():
            continue
        for k, v in json.loads(lp.read_text()).items():
            if not v.get("clean_clip") or v.get("raptor_visible") or v.get("juvenile_begging"):
                continue
            nt = v.get("notes") or ""
            if re.search(r"\b(flying|fly|swoop|circl|swirl|overhead|sky|flapping|airborne)\b", nt, re.I):
                fly_keys.add(k)
            elif re.search(r"\b(perch|perched|standing|railing|bench|wire|branch|fence|ledge|post|bowl)\b", nt, re.I):
                perch_keys.add(k)
    return fly_keys, perch_keys


def main():
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    run = Run("0128 — render blind locomotion sheets", stages=["select", "render"])

    with run.stage("select") as st:
        manifest = {m["key"]: m for m in json.loads((SRC_CACHE / "manifest.json").read_text())}
        audio = json.loads((SRC_CACHE / "audio_records.json").read_text())
        vision = {r["key"]: r for r in json.loads((SRC_CACHE / "vision_tracks.json").read_text()) if r.get("ok")}
        prior_fly, prior_perch = _prior_visual_hints()

        seen_sha = set()
        fly_pool = []
        perch_pool = []

        for r in sorted(audio, key=lambda x: x["key"]):
            if r.get("has_raptor") or r.get("n_caws", 0) < 1:
                continue
            k = r["key"]
            m = manifest.get(k)
            if not m:
                continue
            title = _get_title(m["video"])
            if BEG_RE.search(title) or RAP_RE.search(title):
                continue
            asha = hashlib.sha256(Path(m["audio"]).read_bytes()).hexdigest()[:16]
            if asha in seen_sha:
                continue
            seen_sha.add(asha)

            v = vision.get(k)
            # Compute visual motion around t_call
            mot_call = 0.0
            n_birds_call = 0
            if v:
                tc = int(round(float(r["t_call"])))
                around = [f for f in v["frames"] if max(0, tc - 2) <= f["t"] <= tc + 3]
                if around:
                    mot_call = float(np.mean([f["crow_motion"] for f in around]))
                    n_birds_call = int(max(f["n_birds"] for f in around))

            title_fly = bool(FLY_RE.search(title))
            title_perch = bool(PERCH_RE.search(title))
            in_pfly = k in prior_fly
            in_pper = k in prior_perch

            entry = {
                "key": k,
                "uploader": r["uploader"],
                "is_american_crow": bool(r["is_american_crow"]),
                "has_bg": bool(r["n_bg_windows"] > 0),
                "focal_low_crowd": bool(r["focal_low_crowd"]),
                "t_call": float(r["t_call"]),
                "duration_s": float(r["duration_s"]),
                "video": m["video"],
                "mot_call": mot_call,
                "fly_priority": (2 if (title_fly or in_pfly) else 0) + (1 if mot_call >= 0.12 else 0),
                "perch_priority": (2 if (title_perch or in_pper) else 0) + (1 if (n_birds_call >= 1 and mot_call <= 0.04) else 0),
            }

            if title_fly or in_pfly or (mot_call >= 0.14 and not title_perch and not in_pper):
                fly_pool.append(entry)
            elif title_perch or in_pper or (n_birds_call >= 1 and mot_call <= 0.03 and not title_fly):
                perch_pool.append(entry)

        # Rank flying candidates: explicit title/prior visual fly first, then low crowd, then bg available, then motion
        fly_pool.sort(
            key=lambda x: (
                -x["fly_priority"],
                not x["focal_low_crowd"],
                not x["has_bg"],
                not x["is_american_crow"],
                -x["mot_call"],
                x["key"],
            )
        )
        sel_fly = []
        sel_keys = set()
        up_f = defaultdict(int)
        for c in fly_pool:
            if len(sel_fly) >= MAX_PER_BUCKET:
                break
            if up_f[c["uploader"]] >= CAP_PER_UPLOADER:
                continue
            up_f[c["uploader"]] += 1
            sel_fly.append(("fly_cand", c))
            sel_keys.add(c["key"])

        # Match American Crow proportion in perched controls
        target_am = sum(1 for _, c in sel_fly if c["is_american_crow"])
        target_ot = len(sel_fly) - target_am

        perch_pool = [c for c in perch_pool if c["key"] not in sel_keys]
        perch_pool.sort(
            key=lambda x: (
                -x["perch_priority"],
                not x["focal_low_crowd"],
                not x["has_bg"],
                x["mot_call"],
                x["key"],
            )
        )
        sel_per = []
        up_p = defaultdict(int)
        for is_am_flag, cap in [(True, target_am), (False, target_ot)]:
            got = 0
            for c in perch_pool:
                if got >= cap:
                    break
                if c["is_american_crow"] != is_am_flag:
                    continue
                if up_p[c["uploader"]] >= CAP_PER_UPLOADER:
                    continue
                up_p[c["uploader"]] += 1
                sel_per.append(("perch_cand", c))
                got += 1

        combined = sel_fly + sel_per
        random.Random(128).shuffle(combined)

        blind_index = []
        tasks = []
        for idx, (bucket, c) in enumerate(combined, start=1):
            bid = f"L{idx:03d}"
            out_png = str(SHEETS_DIR / f"{bid}.png")
            blind_index.append({
                "blind_id": bid,
                "key": c["key"],
                "uploader": c["uploader"],
                "auto_bucket": bucket,
                "is_american_crow": c["is_american_crow"],
                "t_call": c["t_call"],
                "duration_s": c["duration_s"],
                "sheet": out_png,
            })
            tasks.append((bid, c["video"], c["t_call"], c["duration_s"], out_png))

        (OUT_DIR / "blind_index.json").write_text(json.dumps(blind_index, indent=2) + "\n")
        st.update(len(blind_index), total=len(blind_index), extra=f"fly={len(sel_fly)}, perch={len(sel_per)}")
        print(f"Selected {len(blind_index)} blind sheets (fly={len(sel_fly)} [AmCrow={target_am}], perch={len(sel_per)} [AmCrow={sum(1 for _, c in sel_per if c['is_american_crow'])}])")

    with run.stage("render") as st:
        st.update(0, total=len(tasks), extra="rendering")
        done = 0
        with ProcessPoolExecutor(max_workers=12) as ex:
            futs = [ex.submit(_render_sheet, t) for t in tasks]
            for fut in as_completed(futs):
                fut.result()
                done += 1
                if done % 20 == 0 or done == len(tasks):
                    st.update(done, total=len(tasks), extra="rendered")
    run.note(f"Rendered {len(tasks)} blind locomotion sheets")


if __name__ == "__main__":
    main()
