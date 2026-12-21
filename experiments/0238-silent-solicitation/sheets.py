"""Local silent contact sheets. Only anonymous numbers and times are rendered."""

import json
import math
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from silent import OUT, Corpus, Run, signature


@lru_cache
def library():
    return Corpus.load().by_key


def frame_grid(key, start, duration, n, w, h):
    # Sample centers of n consecutive bins. Reset timestamps for the sampling
    # grid, so a seek does not leave an initial block of repeated frames.
    path = library()[key].video
    fps = n / duration
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-ss",
            str(start),
            "-i",
            path,
            "-t",
            str(duration + 0.01),
            "-an",
            "-vf",
            f"setpts=PTS-STARTPTS,fps={fps:.8f},scale={w}:{h}:force_original_aspect_ratio=decrease:flags=area,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1",
            "-frames:v",
            str(n),
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ],
        check=True,
        capture_output=True,
        timeout=150,
    ).stdout
    x = np.frombuffer(raw, dtype="u1").reshape(-1, h, w, 3)
    assert 1 <= len(x) <= n, (key, len(x))
    return x


def font(size):
    return ImageFont.truetype("DejaVuSans-Bold.ttf", size)


def sequence(row, w=178, h=150, n=8):
    span = min(row["secs"] - 0.12, 16.0)
    mid = row["at"]
    start = max(0, min(row["secs"] - 0.12 - span, mid - 0.48 * span))
    x = frame_grid(row["key"], start, span, n, w, h)
    sheet = Image.new("RGB", (w * n + 64, h), (24, 29, 33))
    draw = ImageDraw.Draw(sheet)
    draw.text((4, 12), f"{row['no']:03}", font=font(20), fill=(253, 220, 114))
    draw.text(
        (4, 54), f"{start:.0f}–\n{start + span:.0f}s", font=font(14), fill="white"
    )
    draw.text((4, h - 28), f"{int(row['secs'])}s", font=font(13), fill=(181, 187, 188))
    for j, frame in enumerate(x):
        sheet.paste(Image.fromarray(frame), (64 + j * w, 0))
    return sheet


def deck():
    return json.loads((OUT / "deck.json").read_text())


def build_deck():
    g = json.loads((OUT / "ranking.json").read_text())
    # First pass mixes high visual scores with keyword positives.
    g = [r for r in g if r["size"] >= 0.065 and r["available"] >= 2]

    def order(r):
        return r["score"] + 0.86 * r["hint"] + 0.5 * (r["both"] >= 2)

    ordered = sorted(g, key=order, reverse=True)
    top = {r["key"]: r for r in ordered[:200]}
    for r in ordered:
        if r["hint"] >= 3 and r["both"] or r["hint"] >= 4:
            top[r["key"]] = r
    rows = list(top.values())
    rng = random.Random(238)
    rng.shuffle(rows)
    for n, r in enumerate(rows, 1):
        r["no"] = n
    assert len({r["key"] for r in rows}) == len(rows)
    print(len(g), len(rows), signature(rows))
    (OUT / "deck.json").write_text(json.dumps(rows))


def render(rows, start=0, folder="overview"):
    path = OUT / folder
    path.mkdir(exist_ok=True)
    library()
    with (
        Run("0238 silent overview " + folder, ["render"]).stage("render") as stage,
        ThreadPoolExecutor(5) as pool,
    ):
        for j in range(start, len(rows), 8):
            items = rows[j : j + 8]
            strips = list(pool.map(sequence, items))
            w, h = strips[0].size
            page = Image.new("RGB", (w, (h + 3) * len(strips)), (95, 100, 107))
            for i, x in enumerate(strips):
                page.paste(x, (0, (h + 3) * i))
            page.save(path / f"{j // 8 + 1:03d}.jpg", quality=88)
            stage.update(j + len(items), len(rows))


def detail(no, start=0, end=None, fps=2, w=248, h=190, cols=6, per=36):
    row = deck()[no - 1]
    end = min(row["secs"] - 0.04, end or row["secs"])
    n = round((end - start) * fps)
    xs = frame_grid(row["key"], start, n / fps, n, w, h)
    path = OUT / "detail"
    path.mkdir(exist_ok=True)
    for offset in range(0, len(xs), per):
        part = xs[offset : offset + per]
        sheet = Image.new(
            "RGB", (w * cols, (h + 18) * math.ceil(len(part) / cols)), (26, 30, 37)
        )
        draw = ImageDraw.Draw(sheet)
        for j, x in enumerate(part):
            a, b = (j % cols) * w, (j // cols) * (h + 18)
            z = offset + j
            draw.text(
                (a + 5, b),
                f"{no:03}   {start + (z + 0.5) / fps:.2f}",
                font=font(13),
                fill=(253, 220, 114),
            )
            sheet.paste(Image.fromarray(x), (a, b + 18))
        sheet.save(path / f"{no:03d}-{start + offset / fps:g}.jpg", quality=92)
    return [no, len(xs), len(range(0, len(xs), per))]


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            no, *bounds = map(float, arg.split(","))
            print(detail(int(no), *bounds))
    else:
        build_deck()
        render(deck())
