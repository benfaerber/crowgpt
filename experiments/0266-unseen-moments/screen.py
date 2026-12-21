"""Muted time-ordered grids from the remainder of previously chosen clips."""

import csv
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0250-at-bill-contact"))
from landmarks import (
    ClipIndex,
    Run,
    crop,
    digest,
    font,
    frame_grid,
    library,
    marks,
    second,
)

# isort: split
from silent import OUT as FIRST
from visual import OUT as SECOND

OUT = FIRST.parent / HERE.name
HZ = 2
COLS = 10
W, H = 138, 99
LINES = 12
FOLDERS = [
    HERE.parent / "0238-silent-solicitation",
    HERE.parent / "0241-independent-displays",
]


def remainder():
    output = []
    for k, (root, cache, g) in enumerate(
        zip(FOLDERS, [FIRST, SECOND], [marks(), second()], strict=True), 1
    ):
        times = {t[0]: t[1:3] for t in json.loads((cache / "times.json").read_text())}
        with (root / "extra.tsv").open() as f:
            extra = list(csv.DictReader(f, delimiter="\t"))
        for r in g:
            if r["kind"] not in ("D", "P"):
                continue
            spans = [times[r["no"]], *r["active"], *r["inactive"]] + [
                (float(a["start"]), float(a["end"]))
                for a in extra
                if int(a["no"]) == r["no"]
            ]
            lo, hi = min(a for a, b in spans), max(b for a, b in spans)
            for a, b in [(0.0, lo), (hi, r["clip"].duration_s - 0.12)]:
                if b - a < 2.25:
                    continue
                i, j = math.ceil(a * HZ), math.floor(b * HZ)
                if j - i < 4:
                    continue
                output.append(
                    {
                        "key": r["key"],
                        "deck": k,
                        "no": r["no"],
                        "kind": r["kind"],
                        "a": i / HZ,
                        "n": j - i,
                    }
                )
    output.sort(key=lambda r: (r["kind"], r["deck"], r["no"], r["a"]))
    return [r | {"seq": i} for i, r in enumerate(output, 1)]


def atlas(v):
    z = ClipIndex.of(v["key"])
    n = v["n"]
    page = Image.new("RGB", (W * COLS, (H + 14) * math.ceil(n / COLS)), "#15202a")
    d = ImageDraw.Draw(page)
    f = font(12)
    for start in range(0, n, 50):
        count = min(n - start, 50)
        a = v["a"] + start / HZ
        x = frame_grid(v["key"], a, count / HZ, count, 600, 450)
        assert len(x) == count
        for i, frame in enumerate(x, start):
            t = v["a"] + (i + 0.5) / HZ
            tile = (
                Image.fromarray(frame)
                .crop(crop(z, t, 600, 450))
                .resize((W, H), Image.Resampling.LANCZOS)
            )
            l, y = (i % COLS) * W, (i // COLS) * (H + 14)
            d.text((l + 2, y), f"{v['seq']:02}    {t:.2f}", font=f, fill="#fde89b")
            page.paste(tile, (l, y + 14))
    return page


def render(rows, tag):
    folder = OUT / tag
    folder.mkdir(exist_ok=True, parents=True)
    page = Image.new("RGB", (W * COLS, (H + 14) * LINES), "#193340")
    n = 0
    with (
        Run(f"0266 Silent scan {tag}", ["pictures"]).stage("pictures") as stage,
        ThreadPoolExecutor(4) as pool,
    ):
        total = sum(v["n"] for v in rows)
        done = 0
        for r, x in zip(rows, pool.map(atlas, rows), strict=True):
            for j in range(0, x.height, H + 14):
                page.paste(
                    x.crop((0, j, x.width, j + H + 14)), (0, n % LINES * (H + 14))
                )
                n += 1
                if n % LINES == 0:
                    page.save(folder / f"{n // LINES:02}.jpg", quality=90)
                    page = Image.new("RGB", page.size, "#193340")
            done += r["n"]
            stage.update(done, total)
    if n % LINES:
        page.crop((0, 0, page.width, n % LINES * (H + 14))).save(
            folder / f"{n // LINES + 1:02}.jpg", quality=90
        )
    print(tag, math.ceil(n / LINES), flush=True)


def main():
    library()
    OUT.mkdir(exist_ok=True, parents=True)
    rows = remainder()
    print(len(rows), digest(rows), flush=True)
    (OUT / "sections.json").write_text(json.dumps(rows))
    for tag in ("D", "P"):
        v = [r for r in rows if r["kind"] == tag]
        print(
            tag,
            len(v),
            len({r["key"] for r in v}),
            sum(r["n"] for r in v) / HZ,
            flush=True,
        )
        if tag in sys.argv[1:]:
            render(v, tag)


if __name__ == "__main__":
    main()
