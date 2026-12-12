"""Experiment 0123 step 2: build 16-frame (4x4) timestamped contact sheets for blind
visual coding of every acoustically usable clip (>=1 pure-Corvus window), plus
1-fps transition zoom strips around candidate takeoff/landing/arrival moments.

Blindness guarantee: blind_index.json contains ONLY opaque key, channel, duration,
title/description, and sheet path — ZERO audio features, BirdNET scores, or counts.

Usage:
    python3 experiments/0123-fixed-cam-posture-and-transitions/make_sheets.py
    python3 experiments/0123-fixed-cam-posture-and-transitions/make_sheets.py --zoom <key> <t_start> <t_end>
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0123-fixed-cam-posture"
SHEETS_DIR = OUT_DIR / "sheets"
ZOOM_DIR = OUT_DIR / "zoom_strips"
TMP_DIR = OUT_DIR / "tmp_frames"
MAX_SPAN_S = 300.0


def _probe_duration(video_path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", video_path,
        ],
        text=True,
    ).strip()
    return float(out)


def _extract_frame(video_path: str, t_s: float, out_jpg: Path) -> bool:
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-ss", f"{max(0.0, t_s):.2f}",
        "-i", video_path, "-frames:v", "1", "-vf", "scale=320:-2", "-q:v", "4",
        str(out_jpg),
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return res.returncode == 0 and out_jpg.exists() and out_jpg.stat().st_size > 0


def _compose_grid(tiles: list[tuple[float, Image.Image]], cols: int, header: str) -> Image.Image:
    w, h = 320, 180
    rows = math.ceil(len(tiles) / cols)
    pad = 4
    header_h = 28
    canvas = Image.new("RGB", (cols * (w + pad) + pad, header_h + rows * (h + pad) + pad), (20, 20, 20))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
        hfont = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
        hfont = font
    draw.text((8, 6), header[:120], fill=(240, 240, 240), font=hfont)
    for idx, (t_s, im) in enumerate(tiles):
        r, c = divmod(idx, cols)
        im_fit = im.resize((w, h), Image.Resampling.LANCZOS)
        x0 = pad + c * (w + pad)
        y0 = header_h + pad + r * (h + pad)
        canvas.paste(im_fit, (x0, y0))
        label = f"#{idx + 1}  t={t_s:.1f}s"
        draw.rectangle([x0 + 2, y0 + 2, x0 + 124, y0 + 22], fill=(0, 0, 0))
        draw.text((x0 + 6, y0 + 4), label, fill=(255, 235, 80), font=font)
    return canvas


def build_contact_sheet(task: dict) -> dict:
    key = task["key"]
    video = task["video"]
    title = task.get("title") or ""
    out_path = SHEETS_DIR / f"{key}.jpg"
    if out_path.exists() and out_path.stat().st_size > 5000:
        return {"key": key, "ok": True, "sheet": str(out_path)}

    try:
        dur = min(_probe_duration(video), MAX_SPAN_S)
    except Exception as ex:  # noqa: BLE001
        return {"key": key, "ok": False, "error": f"probe failed: {ex}"[:160]}
    if dur < 1.0:
        return {"key": key, "ok": False, "error": "duration < 1s"}

    t_list = [dur * (i + 0.5) / 16.0 for i in range(16)]
    tiles = []
    clip_tmp = TMP_DIR / key
    clip_tmp.mkdir(parents=True, exist_ok=True)
    for idx, t_s in enumerate(t_list):
        fp = clip_tmp / f"f{idx:02d}.jpg"
        if _extract_frame(video, t_s, fp):
            with Image.open(fp) as im:
                tiles.append((t_s, im.convert("RGB")))
            try:
                fp.unlink()
            except OSError:
                pass
    try:
        clip_tmp.rmdir()
    except OSError:
        pass
    if not tiles:
        return {"key": key, "ok": False, "error": "no frames extracted"}
    grid = _compose_grid(tiles, cols=4, header=f"{key} | {title}")
    grid.save(out_path, quality=85)
    return {"key": key, "ok": True, "sheet": str(out_path)}


def build_zoom(key: str, t_start: float, t_end: float) -> Path:
    manifest = {m["key"]: m for m in json.loads((OUT_DIR / "manifest.json").read_text())}
    m = manifest[key]
    ZOOM_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    t0 = max(0.0, float(t_start))
    t1 = min(MAX_SPAN_S, float(t_end))
    step = 1.0 if (t1 - t0) <= 30.0 else max(1.0, round((t1 - t0) / 30.0, 1))
    times = []
    cur = t0
    while cur <= t1 + 1e-6:
        times.append(cur)
        cur += step
    tiles = []
    z_tmp = TMP_DIR / f"z_{key}_{int(t0)}_{int(t1)}"
    z_tmp.mkdir(parents=True, exist_ok=True)
    for idx, t_s in enumerate(times):
        fp = z_tmp / f"z{idx:03d}.jpg"
        if _extract_frame(m["video"], t_s, fp):
            with Image.open(fp) as im:
                tiles.append((t_s, im.convert("RGB")))
            try:
                fp.unlink()
            except OSError:
                pass
    try:
        z_tmp.rmdir()
    except OSError:
        pass
    out = ZOOM_DIR / f"{key}_{int(t0)}_{int(t1)}.jpg"
    grid = _compose_grid(tiles, cols=5, header=f"ZOOM {key} [{t0:.0f}s..{t1:.0f}s] | {m.get('title', '')}")
    grid.save(out, quality=85)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zoom", nargs=3, metavar=("KEY", "T_START", "T_END"))
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    if args.zoom:
        out = build_zoom(args.zoom[0], float(args.zoom[1]), float(args.zoom[2]))
        print(out)
        return

    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {m["key"]: m for m in json.loads((OUT_DIR / "manifest.json").read_text())}
    records = json.loads((OUT_DIR / "records.json").read_text())
    usable_keys = sorted(r["key"] for r in records if r.get("ok") and r.get("n_pure_corvus_w", 0) >= 1)

    tasks = [manifest[k] for k in usable_keys if k in manifest]
    out_map = {}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(build_contact_sheet, t): t["key"] for t in tasks}
        for fut in as_completed(futs):
            res = fut.result()
            out_map[res["key"]] = res

    blind_index = []
    for k in usable_keys:
        m = manifest[k]
        res = out_map.get(k, {})
        if not res.get("ok"):
            continue
        blind_index.append({
            "key": k,
            "channel": m["channel"],
            "channel_overlap_0104": m["channel_overlap_0104"],
            "duration_s": round(min(float(m["duration_s"]), MAX_SPAN_S), 1),
            "predator_hint": m["predator_hint"],
            "posture_hint": m["posture_hint"],
            "title": m["title"],
            "description": m["description"],
            "sheet": res["sheet"],
        })
    (OUT_DIR / "blind_index.json").write_text(json.dumps(blind_index, indent=2) + "\n")
    print(f"Sheets built: {len(blind_index)}/{len(usable_keys)} -> {OUT_DIR / 'blind_index.json'}")


if __name__ == "__main__":
    main()
