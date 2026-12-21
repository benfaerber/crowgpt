"""Shuffle and render anonymous moments from a frozen search."""

import hashlib
import json
import random
from concurrent.futures import ThreadPoolExecutor

from PIL import Image, ImageDraw
from unseen import HERE, OUT, Run

# isort: split
from closer import crop
from sheets import font, frame_grid, library
from silent import ClipIndex

PER = 12
W, H = 166, 119


def order():
    pairs = json.loads((OUT / "pairs.json").read_text())["pairs"]
    assert len(pairs) == len({v["uploader"] for v in pairs}) == 230
    a = [
        {"key": v["key"], "t": round(v[k]["t"], 6), "id": j, "side": k}
        for j, v in enumerate(pairs)
        for k in ["target", "control"]
    ]
    random.Random(244).shuffle(a)
    return [r | {"no": i} for i, r in enumerate(a, 1)]


def digest(a):
    return hashlib.sha256(json.dumps(a, sort_keys=True).encode()).hexdigest()


def sheet(r):
    z = ClipIndex.of(r["key"])
    x = frame_grid(r["key"], r["t"] - 1.125, 2.25, 9, 840, 630)
    assert len(x) == 9
    canvas = Image.new("RGB", (9 * W + 44, H + 6), "#162431")
    d = ImageDraw.Draw(canvas)
    d.text((3, 30), f"{r['no']:03}", font=font(17), fill="#ffdd88")
    for j, frame in enumerate(x):
        t = r["t"] + (j - 4) * 0.25
        y = (
            Image.fromarray(frame)
            .crop(crop(z, t, 840, 630))
            .resize((W, H), Image.Resampling.LANCZOS)
        )
        l = 44 + j * W
        canvas.paste(y, (l, 4))
        if 2 <= j <= 6:
            d.rectangle((l, 0, l + W - 1, 3), fill="#fff1ad" if j == 4 else "#cf9b40")
    return canvas


def main():
    assert (HERE / "LOCK.md").is_file()
    a = order()
    p = OUT / "reading"
    p.mkdir(exist_ok=True)
    print(len(a), digest(a), flush=True)
    library()
    with (
        Run("0244 paired silent moments", ["crop"]).stage("crop") as stage,
        ThreadPoolExecutor(5) as pool,
    ):
        for start in range(0, len(a), PER):
            v = a[start : start + PER]
            path = p / f"{start // PER + 1:02}.jpg"
            if not path.exists():
                items = list(pool.map(sheet, v))
                w, h = items[0].size
                out = Image.new("RGB", (w, len(items) * h))
                for j, r in enumerate(items):
                    out.paste(r, (0, j * h))
                out.save(path, quality=94)
            stage.update(start + len(v), len(a))


if __name__ == "__main__":
    main()
