"""Anonymous silent frames, eight per second, for every earlier contact in D."""

import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0241-independent-displays"))
from replicate import marks, second

# isort: split
from closer import crop
from sheets import font, frame_grid, library
from silent import OUT as SOURCE
from silent import ClipIndex, Run

OUT = SOURCE.parent / HERE.name
HZ = 8
W, H = 224, 160
PER = 24
PAGE = 3


def events():
    g = []
    for s, rows in enumerate([marks(), second()], 1):
        for r in rows:
            if r["kind"] != "D":
                continue
            for t in r["contacts"]:
                a = max(0, t - 1.5)
                n = min(PER, int((r["clip"].duration_s - a - 0.04) * HZ))
                g.append(
                    {
                        "deck": s,
                        "no": r["no"],
                        "key": r["key"],
                        "t": t,
                        "a": round(a, 5),
                        "n": n,
                        "seq": len(g) + 1,
                    }
                )
    return g


def digest(rows):
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def render(v):
    z = ClipIndex.of(v["key"])
    a = v["a"]
    n = v["n"]
    x = frame_grid(v["key"], a, n / HZ, n, 960, 720)
    assert len(x) == n
    img = Image.new("RGB", (8 * W, 3 * (H + 14)), "#101c24")
    draw = ImageDraw.Draw(img)
    f = font(12)
    for i, frame in enumerate(x):
        t = a + (i + 0.5) / HZ
        tile = (
            Image.fromarray(frame)
            .crop(crop(z, t, 960, 720))
            .resize((W, H), Image.Resampling.LANCZOS)
        )
        l = (i % 8) * W
        y = (i // 8) * (H + 14)
        draw.text((l + 3, y), f"{v['seq']:02}     {i + 1:02}", fill="#ffde84", font=f)
        img.paste(tile, (l, y + 14))
    return img


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    library()
    rows = events()
    print(len(rows), digest(rows), flush=True)
    (OUT / "events.json").write_text(json.dumps(rows))
    with (
        Run("0250 checking contacts", ["frames"]).stage("frames") as stage,
        ThreadPoolExecutor(4) as pool,
    ):
        for i in range(0, len(rows), PAGE):
            path = OUT / f"sheet-{i // PAGE + 1:02}.jpg"
            if not path.exists():
                v = list(pool.map(render, rows[i : i + PAGE]))
                img = Image.new("RGB", (8 * W, len(v) * (v[0].height + 5)), "#329292")
                for j, u in enumerate(v):
                    img.paste(u, (0, j * (u.height + 5)))
                img.save(path, quality=94)
            stage.update(min(i + PAGE, len(rows)), len(rows))


if __name__ == "__main__":
    main()
