"""Select labeled diagnostics from inside already evaluated windows."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0255-visible-call-change"))
from sounds import Run, spectra

# isort: split
from compare import pairs
from development import development
from marked import DATA, by
from sheets import frame_grid
from spectrum import SR, WINDOW

OUT = DATA / "experiments" / HERE.name
__all__ = [
    "DATA",
    "HERE",
    "OUT",
    "SR",
    "WINDOW",
    "Run",
    "by",
    "candidates",
    "development",
    "spectra",
]


def choice(r):
    p = pairs(r)
    if p is None:
        return
    i, j = p
    db, score = r["f"]["db"], r["f"]["strong"]
    t = r["t"] + np.nan_to_num(r["stream_offset"])
    m = r["clip"].duration_s
    # Leave breathing room on either side for video and avoid falling
    # outside the reviewed intervals after the small stream offset.
    masks = []
    for key in ("active", "inactive"):
        masks.append(np.any([(t >= a) & (t + 0.45 <= b) for a, b in r[key]], 0))
    ok = (
        masks[0][i]
        & masks[1][j]
        & (np.minimum(t[i], t[j]) > 0.75)
        & (np.maximum(t[i], t[j]) + 1.2 < m)
    )
    if not np.any(ok):
        return
    d = score[i] - score[j]
    order = np.mean(0.5 + 0.5 * np.sign(d))
    criterion = (
        np.sign(order - 0.5) * d
        - 0.16 * abs(db[i] - db[j])
        + 0.02 * np.maximum(-30.0, np.minimum(db[i], db[j]) + 30)
    )
    k = int(np.argmax(np.where(ok, criterion, -np.inf)))
    a, b = int(i[k]), int(j[k])
    return {
        "set": int(r["deck"]),
        "no": int(r["no"]),
        "ix": [a, b],
        "time": [t[a], t[b]],
        "difference": d[k],
        "rank": order,
        "db": list(db[[a, b]]),
        "score": list(score[[a, b]]),
        "both": r["both"],
        "note": r["note"],
        "offset": float(r["stream_offset"]),
    }


def candidates(g):
    return sorted(
        [
            (r, v)
            for r in g
            if abs(r["stream_offset"]) < 0.12 and (v := choice(r)) is not None
        ],
        key=lambda a: -a[1]["difference"],
    )


def pair_image(row):
    r, v = row
    w, h = 166, 126
    out = Image.new("RGB", (w * 4 + 116, h), "#121419")
    f = ImageFont.truetype("DejaVuSans.ttf", 14)
    draw = ImageDraw.Draw(out)
    for n, s in enumerate(
        [
            f"{v['set']} / {v['no']}",
            f"{v['rank']:.2f} rank",
            f"{v['score'][0]:.2f} → {v['score'][1]:.2f}",
            f"{v['db'][0]:.1f} / {v['db'][1]:.1f}",
            v["note"][:13],
        ]
    ):
        draw.text((1, 3 + 20 * n), s, font=f, fill="#e5eee5")
    for s, time in enumerate(v["time"]):
        for j, frame in enumerate(frame_grid(r["key"], time - 0.05, 0.55, 2, w, h)):
            out.paste(Image.fromarray(frame), (116 + (s * 2 + j) * w, 0))
    return out


def preview():
    OUT.mkdir(exist_ok=True, parents=True)
    v = candidates(spectra())
    (OUT / "examples.json").write_text(json.dumps([r for _, r in v]))
    with (
        Run("0264 Display examples", ["frames"]).stage("frames") as stage,
        ThreadPoolExecutor(4) as pool,
    ):
        for i, pic in enumerate(pool.map(pair_image, v)):
            if i % 16 == 0:
                image = Image.new("RGB", (pic.width * 2, pic.height * 8), "#121419")
            image.paste(pic, (i % 2 * pic.width, (i % 16) // 2 * pic.height))
            if i % 16 == 15 or i == len(v) - 1:
                image.save(OUT / f"panel{i // 16}.jpg", quality=91)
            stage.update(i + 1, len(v))
    print(len(v))


if __name__ == "__main__":
    preview()
