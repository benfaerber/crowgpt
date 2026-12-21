"""A closer visual pass, still without audio. Time stamps are in seconds."""

import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from sheets import OUT, Run, deck, font, frame_grid, library, signature
from silent import HERE, ClipIndex

W, H = 190, 136


def window(r, duration=18):
    length = min(r["secs"] - 0.12, duration)
    start = max(0, min(r["secs"] - 0.12 - length, r["at"] - 0.48 * length))
    return round(start * 4) / 4, length


def crop(z, t, w, h):
    a = z.meta["width"] / z.meta["height"]
    w0, h0 = min(h * a, w), min(h, w / a)
    x0, y0 = (w - w0) / 2, (h - h0) / 2
    keep = (
        z.labelled(("bird",))
        & (z.det_score > 0.40)
        & (np.abs(z.det_frame / z.fps - t) <= 0.34)
    )
    x = z.det_box[keep]
    if not len(x):
        x = np.array([[0, 0, 1, 1]])
    left, top = x[:, :2].min(0)
    right, bottom = x[:, 2:].max(0)
    cx, cy = x0 + w0 * (left + right) / 2, y0 + h0 * (top + bottom) / 2
    scale = np.clip(
        1.22 * max((right - left) * w0 / W, (bottom - top) * h0 / H),
        1,
        min(w / W, h / H),
    )
    p, q = W * scale, H * scale
    xo, yo = np.clip(cx - p / 2, 0, w - p), np.clip(cy - q / 2, 0, h - q)
    return (round(xo), round(yo), round(xo + p), round(yo + q))


def draw(r, start=None, end=None, fps=2, names=None, w=W, h=H, cols=6, dest=OUT):
    no = r["no"]
    if start is None:
        start, span = window(r)
        end = start + span
    n = round((end - start) * fps)
    frames = frame_grid(r["key"], start, n / fps, n, 720, 540)
    z = ClipIndex.of(r["key"])
    path = dest / "zoom"
    path.mkdir(exist_ok=True)
    page = Image.new(
        "RGB", (w * cols, (h + 16) * math.ceil(len(frames) / cols)), (24, 28, 37)
    )
    mask = ImageDraw.Draw(page)
    f = font(12)
    for j, x in enumerate(frames):
        t = start + (j + 0.5) / fps
        a, b = (j % cols) * w, (j // cols) * (h + 16)
        tile = (
            Image.fromarray(x)
            .crop(crop(z, t, 720, 540))
            .resize((w, h), Image.Resampling.LANCZOS)
        )
        mask.text((a + 4, b), f"{no:03}  {t:05.2f}", font=f, fill=(246, 219, 115))
        page.paste(tile, (a, b + 16))
    page.save(path / ((names or f"{no:03}") + ".jpg"), quality=93)
    return [no, start, end, n, len(frames)]


def main():
    g = deck()
    library()
    screen = json.loads((HERE / "screen.json").read_text())
    assert signature(g) == screen["signature"]
    chosen = [g[k - 1] for k in screen["inspect"]]
    with (
        Run("0238 close frames", ["zoom"]).stage("zoom") as stage,
        ThreadPoolExecutor(4) as pool,
    ):
        times = []
        for j, v in enumerate(pool.map(draw, chosen), 1):
            times.append(v)
            if j % 4 == 0 or j == len(chosen):
                stage.update(j, len(chosen))
    (OUT / "times.json").write_text(json.dumps(times))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            no, a, b, hz = map(float, arg.split(","))
            print(
                draw(deck()[int(no) - 1], a, b, hz, f"{int(no):03}-{a:g}", w=218, h=158)
            )
    else:
        main()
