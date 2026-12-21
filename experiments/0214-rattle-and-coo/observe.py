"""Pilot atlas of short, date-separated rattle recordings."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.fft import rfft
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0213-rattle-transfer"))
from rattle import F, labels, save

OUT = F.DATA / "experiments" / HERE.name


def candidates():
    for r in F.corpus():
        t = labels(r)
        if t["half"] == 0 and t["category"] == "positive":
            yield r | t


def spectrum(y, step=64, size=512):
    x = np.lib.stride_tricks.sliding_window_view(np.pad(y, size // 2), size)[::step]
    return abs(rfft(x * np.hanning(size).astype("f"), axis=1)) ** 2


def show(p):
    db = 10 * np.log10(gaussian_filter(p, (0.75, 0.5)) + 1e-12)
    relative = db - np.percentile(db, 10, axis=0)
    peak = np.percentile(db, 99.93)
    color = np.clip((db - peak + 55) / 55, 0, 1)
    snr = np.clip((relative - 3) / 36, 0, 1)
    rgb = np.stack(
        [color**1.2, snr * 0.7 + color * 0.3, 0.65 * color + 0.3 * snr], axis=2
    )
    return Image.fromarray((np.clip(rgb[::-1, :], 0, 1) * 255).astype("uint8"))


def display(rows, output):
    h = 198
    step = 64
    sheet = Image.new("RGB", (1100, h * len(rows)), "#121a1e")
    draw = ImageDraw.Draw(sheet)
    for i, (text, y) in enumerate(rows):
        view = show(spectrum(y, step).T[:177])
        x = 96
        v = i * h
        sheet.paste(view, (x, v))
        draw.text((3, v + 26), text, fill="#ffffff")
        for f in [500, 1000, 2000, 3000, 4000, 5000]:
            a = v + 176 - int(f * 512 / 16000)
            draw.line((x - 4, a, x, a), fill="#adf1e3")
        for k in range(0, min(1000, view.width), 25):
            draw.line(
                (x + k, v + 176, x + k, v + 180 + (3 if k % 125 == 0 else 0)),
                fill="#7faca0",
            )
            if k % 125 == 0:
                draw.text((x + k - 6, v + 183), str(k / 250), fill="#fff")
    sheet.save(output)


def pilots(records, coo):
    g = [r for r in records if r["coo"] == coo]
    short = []
    for r in g:
        y = F.load(r)
        short.append((len(y), r, y))
    return sorted(short, key=lambda t: t[0])[:6]


def main():
    d = list(candidates())
    OUT.mkdir(exist_ok=True, parents=True)
    print(len(d), Counter((r["coo"], r["lc"], r["mave"]) for r in d))
    out = []
    for condition in [True, False]:
        rows = []
        for length, r, y in pilots(d, condition):
            name = f"D{len(out) + 1:02}"
            label = "L.C." if r["lc"] else "Mave" if r["mave"] else "other"
            rows.append(
                (
                    f"{name}  {label}\n{length / 16000:.2f}s\n{'click' if r['click'] else ''}",
                    y[:64000],
                )
            )
            out.append(
                {
                    "name": name,
                    "coo": condition,
                    "click": r["click"],
                    "seconds": length / 16000,
                }
            )
        display(rows, OUT / ("pilot-coo.png" if condition else "pilot-other.png"))
    save(HERE / "pilot.json", out)


if __name__ == "__main__":
    main()
