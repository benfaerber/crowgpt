"""Experiment 0127 step 1: select up to 80 adult food candidates and 80 matched
adult non-food candidates from 0126's cached usable Corvus clips (excluding
raptors, juvenile/begging text, and exact audio duplicates), shuffle into
opaque blind IDs (F001..F160), and render 4x4 timestamped contact sheets
strictly blind to titles, audio features, and buckets.

Usage:
    analyzer/photo/.venv/bin/python \
        experiments/0127-food-here-call/make_sheets.py
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import random
import re
import subprocess
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
SRC_CACHE = DATA_DIR / "experiments" / "0126-video-summon-call"
OUT_DIR = DATA_DIR / "experiments" / "0127-food-here-call"
SHEETS_DIR = OUT_DIR / "sheets"

FOOD_RE = re.compile(
    r"\b(food|feed|feeding|fed|peanut|peanuts|walnut|walnuts|cashew|cashews|snack|snacks|treat|treats|"
    r"meat|egg|eggs|bread|kibble|breakfast|lunch|dinner|eat|eating|eats|feeder|suet|cheese|chicken|"
    r"pizza|fries|carcass|carrion|scaveng\w*|forag\w*|almond|almonds|fruit|berry|berries|seeds?)\b",
    re.I,
)
FOOD_CALL_RE = re.compile(
    r"(food call|dinner bell|calling.*(friend|fam|mate|flock|others|budd|me for)|"
    r"summon|for food|for peanut|want.*peanut|ask.*food|demand.*food|breakfast|stash)",
    re.I,
)
BEG_RE = re.compile(
    r"\b(baby|babies|fledg\w*|juvenile|chick|chicks|nestling|young|beg|begging|begs|junior|mom|mum|dad|parent|parents|k8d|kid)\b",
    re.I,
)
RAPTOR_RE = re.compile(
    r"\b(hawk|hawks|owl|owls|eagle|eagles|falcon|falcons|osprey|kestrel|predator|mob|mobbing|mobbed|"
    r"cat|cats|dog|dogs|fox|coyote|snake|raccoon|squirrel)\b",
    re.I,
)

MAX_PER_BUCKET = 80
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


def main():
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {m["key"]: m for m in json.loads((SRC_CACHE / "manifest.json").read_text())}
    audio = json.loads((SRC_CACHE / "audio_records.json").read_text())

    # Deduplicate by exact audio SHA-256 first (sorted by key)
    seen_sha = set()
    food_cands = []
    nonfood_cands = []

    for r in sorted(audio, key=lambda x: x["key"]):
        if r.get("has_raptor"):
            continue
        k = r["key"]
        m = manifest.get(k)
        if not m:
            continue
        title = _get_title(m["video"])
        if not title:
            continue
        if BEG_RE.search(title) or RAPTOR_RE.search(title):
            continue
        asha = hashlib.sha256(Path(m["audio"]).read_bytes()).hexdigest()[:16]
        if asha in seen_sha:
            continue
        seen_sha.add(asha)

        has_food = bool(FOOD_RE.search(title))
        explicit_fc = bool(FOOD_CALL_RE.search(title))
        entry = {
            "key": k,
            "uploader": r["uploader"],
            "is_american_crow": bool(r["is_american_crow"]),
            "has_bg": bool(r["n_bg_windows"] > 0),
            "focal_low_crowd": bool(r["focal_low_crowd"]),
            "explicit_food_call_text": explicit_fc,
            "has_food_text": has_food,
            "t_call": float(r["t_call"]),
            "duration_s": float(r["duration_s"]),
            "video": m["video"],
        }
        if has_food:
            food_cands.append(entry)
        else:
            nonfood_cands.append(entry)

    # Sort food candidates: prioritize explicit food-call text, then bg available, then American Crow, then opaque key
    food_cands.sort(
        key=lambda x: (
            not x["explicit_food_call_text"],
            not x["has_bg"],
            not x["is_american_crow"],
            x["key"],
        )
    )
    selected_food = []
    up_f = defaultdict(int)
    for c in food_cands:
        if len(selected_food) >= MAX_PER_BUCKET:
            break
        if up_f[c["uploader"]] >= CAP_PER_UPLOADER:
            continue
        up_f[c["uploader"]] += 1
        selected_food.append(("food_cand", c))

    # Match American Crow proportion in non-food controls
    target_am = sum(1 for _, c in selected_food if c["is_american_crow"])
    target_other = len(selected_food) - target_am

    rng_pick = random.Random(127)
    nf_am = [c for c in nonfood_cands if c["is_american_crow"] and c["has_bg"]]
    nf_am_nobg = [c for c in nonfood_cands if c["is_american_crow"] and not c["has_bg"]]
    nf_ot = [c for c in nonfood_cands if not c["is_american_crow"] and c["has_bg"]]
    nf_ot_nobg = [c for c in nonfood_cands if not c["is_american_crow"] and not c["has_bg"]]
    for lst in (nf_am, nf_am_nobg, nf_ot, nf_ot_nobg):
        rng_pick.shuffle(lst)

    selected_nf = []
    up_nf = defaultdict(int)
    for pool, cap in [(nf_am + nf_am_nobg, target_am), (nf_ot + nf_ot_nobg, target_other)]:
        got = 0
        for c in pool:
            if got >= cap:
                break
            if up_nf[c["uploader"]] >= CAP_PER_UPLOADER:
                continue
            up_nf[c["uploader"]] += 1
            selected_nf.append(("nonfood_cand", c))
            got += 1

    combined = selected_food + selected_nf
    rng_shuf = random.Random(127)
    rng_shuf.shuffle(combined)

    blind_index = []
    tasks = []
    for idx, (bucket, c) in enumerate(combined, start=1):
        bid = f"F{idx:03d}"
        out_png = str(SHEETS_DIR / f"{bid}.png")
        blind_index.append({
            "blind_id": bid,
            "key": c["key"],
            "uploader": c["uploader"],
            "text_bucket": bucket,
            "has_food_text": c["has_food_text"],
            "explicit_food_call_text": c["explicit_food_call_text"],
            "is_american_crow": c["is_american_crow"],
            "t_call": c["t_call"],
            "duration_s": c["duration_s"],
            "sheet": out_png,
        })
        tasks.append((bid, c["video"], c["t_call"], c["duration_s"], out_png))

    (OUT_DIR / "blind_index.json").write_text(json.dumps(blind_index, indent=2) + "\n")
    print(
        f"Selected {len(blind_index)} blind sheets "
        f"(food_cand={len(selected_food)} [AmCrow={target_am}], "
        f"nonfood_cand={len(selected_nf)} [AmCrow={sum(1 for _, c in selected_nf if c['is_american_crow'])}])"
    )

    with ProcessPoolExecutor(max_workers=12) as ex:
        futs = [ex.submit(_render_sheet, t) for t in tasks]
        ok = sum(1 for fut in as_completed(futs) if fut.result()[1])
    print(f"Rendered {ok}/{len(tasks)} contact sheets to {SHEETS_DIR}")


if __name__ == "__main__":
    main()
