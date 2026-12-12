"""Experiment 0122 step 2: build 16-frame (4x4) timestamped contact sheets for blind
visual coding of every acoustically usable clip (>=1 pure-Corvus window), plus optional
1-fps transition zoom strips around candidate takeoff/landing moments.

Reads data/experiments/0122-confirmatory-posture/manifest.json + records.json (using
only the usability gate n_pure_corvus_w >= 1; blind_index.json carries ZERO audio
features or model scores).

Usage:
    # Build 4x4 contact sheets for all acoustically usable clips:
    python3 experiments/0122-confirmatory-posture-and-transitions/make_sheets.py

    # Build a 1-fps zoom filmstrip for one clip between t_start and t_end:
    python3 experiments/0122-confirmatory-posture-and-transitions/make_sheets.py \
        --zoom <key> <t_start> <t_end>
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0122-confirmatory-posture"
SHEETS_DIR = OUT_DIR / "sheets"
ZOOM_DIR = OUT_DIR / "zoom_strips"
MAX_SPAN_S = 180.0


def _probe_duration(video_path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            video_path,
        ],
        text=True,
    ).strip()
    return float(out)


def _extract_frame(video_path: str, t_s: float, out_jpg: Path) -> bool:
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-ss",
        f"{max(0.0, t_s):.2f}",
        "-i",
        video_path,
        "-frames:v",
        "1",
        "-vf",
        "scale=320:-2",
        "-q:v",
        "4",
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
        draw.rectangle([x0 + 2, y0 + 2, x0 + 118, y0 + 22], fill=(0, 0, 0))
        draw.text((x0 + 6, y0 + 4), label, fill=(255, 235, 80), font=font)
    return canvas


def build_contact_sheet(task: dict) -> dict:
    key = task["key"]
    video = task["video"]
    title = task.get("title") or ""
    pred_hint = task.get("predator_hint") or ""
    out_path = SHEETS_DIR / f"{key}.jpg"
    if out_path.exists() and out_path.stat().st_size > 5000:
        return {"key": key, "ok": True, "sheet": str(out_path)}

    try:
        dur = min(_probe_duration(video), MAX_SPAN_S)
    except Exception as ex:  # noqa: BLE001
        return {"key": key, "ok": False, "error": f"probe failed: {ex}"[:160]}
    if dur < 1.0:
        return {"key": key, "ok": False, "error": "duration < 1s"}

    # 16 evenly spaced frames across [4%, 96%] of span (up to 180 s)
    fracs = [0.04 + 0.92 * i / 15.0 for i in range(16)]
    times = [round(dur * f, 2) for f in fracs]

    tmp_dir = OUT_DIR / "tmp_frames" / key
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tiles = []
    for i, t_s in enumerate(times):
        f_jpg = tmp_dir / f"f{i:02d}.jpg"
        if _extract_frame(video, t_s, f_jpg):
            with Image.open(f_jpg) as im:
                tiles.append((t_s, im.convert("RGB")))
            try:
                f_jpg.unlink()
            except OSError:
                pass
    try:
        tmp_dir.rmdir()
    except OSError:
        pass

    if not tiles:
        return {"key": key, "ok": False, "error": "no frames extracted"}
    header = f"{key} | hint={pred_hint} | dur={dur:.0f}s | {title}"
    grid = _compose_grid(tiles, cols=4, header=header)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    grid.save(out_path, quality=85)
    return {"key": key, "ok": True, "sheet": str(out_path), "span_s": round(dur, 2)}


def build_zoom_strip(key: str, t_start: float, t_end: float, step_s: float = 1.0) -> Path:
    manifest = {m["key"]: m for m in json.loads((OUT_DIR / "manifest.json").read_text())}
    m = manifest[key]
    video = m["video"]
    dur = _probe_duration(video)
    lo = max(0.0, t_start)
    hi = min(dur, t_end)
    times = []
    t = lo
    while t <= hi + 1e-6 and len(times) < 36:
        times.append(round(t, 2))
        t += step_s

    tmp_dir = OUT_DIR / "tmp_frames" / f"zoom_{key}"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tiles = []
    for i, ts in enumerate(times):
        f_jpg = tmp_dir / f"z{i:02d}.jpg"
        if _extract_frame(video, ts, f_jpg):
            with Image.open(f_jpg) as im:
                tiles.append((ts, im.convert("RGB")))
            try:
                f_jpg.unlink()
            except OSError:
                pass
    try:
        tmp_dir.rmdir()
    except OSError:
        pass

    ZOOM_DIR.mkdir(parents=True, exist_ok=True)
    out_path = ZOOM_DIR / f"{key}_{int(lo)}_{int(hi)}.jpg"
    header = f"ZOOM {key} | {lo:.0f}s..{hi:.0f}s (step {step_s:.1f}s) | {m.get('title', '')}"
    grid = _compose_grid(tiles, cols=6, header=header)
    grid.save(out_path, quality=88)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zoom", nargs=3, metavar=("KEY", "T_START", "T_END"))
    ap.add_argument("--step", type=float, default=1.0)
    args = ap.parse_args()

    if args.zoom:
        key, t0, t1 = args.zoom[0], float(args.zoom[1]), float(args.zoom[2])
        p = build_zoom_strip(key, t0, t1, step_s=args.step)
        print(p)
        return

    manifest = json.loads((OUT_DIR / "manifest.json").read_text())
    records = {r["key"]: r for r in json.loads((OUT_DIR / "records.json").read_text())}
    usable = [
        m for m in manifest
        if m["key"] in records and records[m["key"]]["n_pure_corvus_w"] >= 1 and Path(m["video"]).exists()
    ]
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    ok_map = {}
    with ProcessPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(build_contact_sheet, m) for m in usable]
        for k, fut in enumerate(as_completed(futs), 1):
            r = fut.result()
            if r.get("ok"):
                ok_map[r["key"]] = r
            if k % 20 == 0 or k == len(usable):
                print(f"sheets: {k}/{len(usable)} (ok={len(ok_map)})", flush=True)

    # Write blind coding index (ZERO audio features or BirdNET scores)
    blind_index = []
    for m in sorted(usable, key=lambda x: x["key"]):
        if m["key"] not in ok_map:
            continue
        blind_index.append(
            {
                "key": m["key"],
                "channel": m["channel"],
                "channel_overlap_0104": m["channel_overlap_0104"],
                "predator_hint": m["predator_hint"],
                "posture_hint": m["posture_hint"],
                "duration_s": m["duration_s"],
                "title": m["title"],
                "description": (m.get("description") or "")[:500],
                "sheet": ok_map[m["key"]]["sheet"],
            }
        )
    (OUT_DIR / "blind_index.json").write_text(json.dumps(blind_index, indent=1))
    print(f"wrote {len(blind_index)} blind entries to {OUT_DIR / 'blind_index.json'}")


if __name__ == "__main__":
    main()
