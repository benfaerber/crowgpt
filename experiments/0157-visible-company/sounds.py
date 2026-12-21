"""Randomize the two acoustic windows independently of visual count."""

import json
import pickle
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "0156-solo-and-exchange")
)
from common import DATA
from display import colors, spec
from measure import decode
from sheets import HERE, OUT, candidates


def selected():
    pairs = list(candidates(json.loads((OUT / "observations.json").read_text())))
    review = json.loads((HERE / "review.json").read_text())
    return [(i, p) for i, (p, v) in enumerate(zip(pairs, review), 1) if abs(v) == 1]


def windows():
    ix = [(i, j, r) for i, p in selected() for j, r in enumerate(p)]
    random.Random(157).shuffle(ix)
    return ix


def stamps():
    data = pickle.loads((DATA / "0154-hearing-a-pause/features.pkl").read_bytes())
    return {
        (rid, t): [int(t - x[1] - x[8]), int(t - x[8]), int(t)]
        for g, rid, who, t, x, *rest in data
        if g == "video"
    }


def crop(r, times):
    y = decode("video", r["rid"])
    t = times[r["rid"], round(r["stop"] * 100) - 14]
    return y[(t[0] - 22) * 160 : (t[-1] + 75) * 160], np.array(t) - t[0] + 22


def main():
    times = stamps()
    for j, (_, _, r) in enumerate(windows()):
        if j % 20 == 0:
            img = Image.new("RGB", (1320, 1300), "#142333")
        y, t = crop(r, times)
        w = 600
        u, v = (j % 2) * 660, ((j % 20) // 2) * 130
        img.paste(colors(spec(y[:, None]), 40).resize((w, 111)), (u + 42, v + 12))
        d = ImageDraw.Draw(img)
        d.text(
            (u + 2, v + 44),
            str(j + 1),
            fill="white",
            font=ImageFont.truetype("DejaVuSans.ttf", 15),
        )
        for a in t:
            i = u + 42 + int(a * 160 / len(y) * w)
            d.rectangle(
                (i, v, i + int(0.12 * 16000 / len(y) * w), v + 8), fill="orange"
            )
        if j % 20 == 19:
            img.save(OUT / f"sound{j // 20}.jpg", quality=92)


if __name__ == "__main__":
    main()
