"""Seconds on silent video only. The selection is fixed before the first view."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw
from visual import HERE, OUT, ClipIndex, Run, candidates, signature

# isort: split
from closer import crop, draw
from sheets import font, frame_grid, library

W, H = 152, 109
PER = 14


def strip(v):
    n = 7
    span = min(v["secs"] - 0.12, 9.45)
    a = min(max(0.0, v["at"] - span / 2), v["secs"] - 0.12 - span)
    images = frame_grid(v["key"], a, span, n, 600, 450)
    z = ClipIndex.of(v["key"])
    canvas = Image.new("RGB", (W * n + 40, H), (22, 29, 34))
    ImageDraw.Draw(canvas).text(
        (3, 25), f"{v['no']:03}", font=font(16), fill=(255, 220, 110)
    )
    for i, x in enumerate(images):
        t = a + (i + 0.5) * span / n
        tile = (
            Image.fromarray(x)
            .crop(crop(z, t, 600, 450))
            .resize((W, H), Image.Resampling.LANCZOS)
        )
        canvas.paste(tile, (40 + i * W, 0))
    return canvas


def overview(g, pool, stage):
    dest = OUT / "overview"
    dest.mkdir(exist_ok=True)
    for start in range(0, len(g), PER):
        path = dest / f"{start // PER + 1:03}.jpg"
        n = min(PER, len(g) - start)
        if not path.exists():
            seq = list(pool.map(strip, g[start : start + n]))
            page = Image.new("RGB", (seq[0].width, (H + 2) * n), (168, 168, 168))
            for j, img in enumerate(seq):
                page.paste(img, (0, j * (H + 2)))
            page.save(path, quality=89)
        stage.update(start + n, len(g))


def inspect(v):
    return draw(v, dest=OUT)


def main():
    g = candidates()
    library()
    mode = sys.argv[1] if len(sys.argv) > 1 else "overview"
    if mode not in ("overview", "inspect"):
        for arg in sys.argv[1:]:
            no, a, b, hz = map(float, arg.split(","))
            print(
                draw(
                    g[int(no) - 1],
                    a,
                    b,
                    hz,
                    f"{int(no):03}-{a:g}",
                    w=212,
                    h=153,
                    dest=OUT,
                )
            )
        return
    with (
        Run("0241 silent " + mode, [mode]).stage(mode) as stage,
        ThreadPoolExecutor(5) as pool,
    ):
        if mode == "overview":
            overview(g, pool, stage)
            return
        screen = json.loads((HERE / "screen.json").read_text())
        assert signature(g) == screen["signature"]
        selected = [g[i - 1] for i in screen["inspect"]]
        times = []
        for i, row in enumerate(pool.map(inspect, selected), 1):
            times.append(row)
            stage.update(i, len(selected))
        (OUT / "times.json").write_text(json.dumps(times))


if __name__ == "__main__":
    main()
