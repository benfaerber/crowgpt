"""An entry must precede a beat projected only from A's observed past."""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0183-hard-exchanges"))
from exchange import ROWS, F, marked, save

# isort: split
from display import colors, spec, stereo
from validation import series

OUT = F.DATA / "experiments" / HERE.name
# Only unambiguous opening assignments in the near-beat cases.
# In particular 14 and 30 name the answering bird only (or uncertain opener).
NAMES = {
    "06": "Necklace",
    "12": "Half Dome",
    "26": "L.C.",
    "29": "Half Dome",
    "43": "B.C.",
    "45": "Half Dome",
    "55": "Half Dome",
    "61": "Necklace",
}
__all__ = ["save", "series"]


def cases(margin=10, mean=False):
    for r in marked():
        if "b" not in r:
            continue
        a = [t for t in r["a"] if t < r["b"]]
        k = len(a)
        if k < 2 or not 30 <= a[-1] - a[-2] <= 110:
            continue
        pace = float(np.diff(a).mean() if mean else a[-1] - a[-2])
        e = r["b"] - a[-1]
        if margin <= e <= pace - margin:
            src = ROWS[r["rid"]]
            follow = len(F.load(src)) / 160 - a[-1]
            yield r | {
                "k": k,
                "pace": pace,
                "elapsed": e,
                "until": follow,
                "next_a": (r["a"][k] - a[-1] if k < len(r["a"]) else None),
                "bird": NAMES.get(r["name"]),
                "site": src["site"],
                "device": src["device"],
                "start": a[-1],
            }


def refs(q, solos, h=120, identity=True, hardware=False):
    if identity and q["bird"] is None:
        return None
    by = defaultdict(list)
    k = q["k"]
    for r in solos:
        if r["date"] == q["date"] or len(r["spans"]) < k:
            continue
        if identity and r["bird"] != q["bird"]:
            continue
        if hardware and (q["site"], q["device"]) != (r["site"], r["device"]):
            continue
        t = [a for a, _ in r["spans"]]
        if not all(30 <= x <= 110 for x in np.diff(t[:k])):
            continue
        if abs(t[k - 1] - t[k - 2] - q["pace"]) > 10:
            continue
        wait = t[k] - t[k - 1] if k < len(t) else float("inf")
        if wait <= q["elapsed"]:
            continue
        if r["duration"] * 100 - t[k - 1] < q["elapsed"]:
            continue
        # Follow all cases to the same elapsed time since the latest A note.
        censored = r["duration"] * 100 - t[k - 1] < h and wait > h
        by[r["date"]].append(
            (int(wait <= h), int(censored), int(abs(wait - q["pace"]) <= 10))
        )
    if not by:
        return None
    y, c, on = np.mean([np.mean(vals, 0) for vals in by.values()], axis=0)
    return {
        "dates": len(by),
        "n": sum(map(len, by.values())),
        "continue_bounds": [y, y + c],
        "on_time_min": on,
    }


def visual(g):
    from PIL import Image, ImageDraw, ImageFont

    OUT.mkdir(exist_ok=True, parents=True)
    tile = Image.new("RGB", (1000, len(g) * 144), "#101826")
    draw = ImageDraw.Draw(tile)
    font = ImageFont.truetype("DejaVuSans.ttf", 14)
    for i, r in enumerate(g):
        v = i * 144
        # Show [-1.25,1.55] seconds centered on the final pre-entry onset.
        audio = stereo(ROWS[r["rid"]])
        cut = np.pad(audio, ((20000, 24800), (0, 0)))[
            r["start"] * 160 : r["start"] * 160 + 44800
        ]
        tile.paste(colors(spec(cut), 56).resize((940, 121)), (55, v))
        draw.text((4, v + 35), r["name"], font=font, fill="#fff")
        for u, lab, c in [
            (0, "A", "white"),
            (r["elapsed"], "B", "orange"),
            (r["pace"], "?", "#91ffff"),
            (120, "|", "white"),
        ]:
            x = 55 + (u + 125) * 940 / 280
            draw.line((x, v + 110, x, v + 125), fill=c, width=2)
            draw.text((x - 4, v + 125), lab, fill=c, font=font)
    tile.save(OUT / "check.png")
