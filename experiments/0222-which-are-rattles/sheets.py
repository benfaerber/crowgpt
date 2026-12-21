"""Blind the origin and direction of new and previously labeled pulse trains."""

import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.fft import rfft
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0220-beyond-the-labels"))
from archive import F, audio, catalog, index, save, strong
from reporting import selected

# isort: split
from transfer import OUT as PRIOR
from transfer import files, readwindow, select, sf

OUT = F.DATA / "experiments" / HERE.name


def cases():
    rng = random.Random(222)
    data = index()
    records = selected(data)
    key = [{"id": r["id"], "kind": "candidate", "train": r["train"]} for r in records]
    lower = selected(
        [r for r in data if not any(strong(t) for t in r["trains"])], lambda t: True
    )
    key.extend(
        {"id": r["id"], "kind": "weak", "train": r["train"]}
        for r in rng.sample(lower, min(30, len(lower)))
    )
    g, _ = select(json.loads((PRIOR / "events.json").read_text()))
    key.extend(
        {"id": r["id"], "kind": "control", "train": s["train"], "time": s["time"]}
        for r, s in g
        if s and strong(s["train"])
    )
    rng.shuffle(key)
    for i, r in enumerate(key):
        r["reverse"] = bool(rng.getrandbits(1))
        r["number"] = i + 1
    return key


def image(y):
    x = np.lib.stride_tricks.sliding_window_view(np.pad(y, 160), 320)[::64]
    p = abs(rfft(x * np.hanning(320).astype("f"), axis=1)[:, :132]) ** 2
    d = 10 * np.log10(gaussian_filter(p, (0.4, 0.6)) + 1e-12)
    hi = np.percentile(d, 99.94)
    snr = d - np.percentile(d, 10, axis=0)
    u = np.clip((d - hi + 52) / 52, 0, 1)
    v = np.clip((snr - 3) / 34, 0, 1)
    return Image.fromarray(
        (
            np.stack([u, 0.83 * u + 0.17 * v, 0.25 * u + 0.7 * v], axis=2).transpose(
                1, 0, 2
            )[::-1]
            * 255
        ).astype("uint8")
    )


def panel(r):
    if r["kind"] == "control":
        with sf.SoundFile(SRC2[r["id"]]["path"]) as f:
            y, _ = readwindow(f, r["time"])
    else:
        y = audio(SRC[r["id"]])
    t = r["train"]
    center = (t["first"] + t["last"]) * 16
    a = max(0, min(len(y) - 32000, center - 16000))
    clip = y[a : a + 32000]
    if r["reverse"]:
        clip = clip[::-1]
    return image(clip)


def main():
    global SRC, SRC2
    OUT.mkdir(exist_ok=True, parents=True)
    key = cases()
    SRC = {r["id"]: r for r in catalog()}
    SRC2 = files()
    font = ImageFont.truetype("DejaVuSans.ttf", 12)
    with (
        F.Run("0222 anonymous pulse sheets", ["views"]).stage("views") as stage,
        ProcessPoolExecutor(6) as pool,
    ):
        for i, v in enumerate(pool.map(panel, key)):
            j = i % 16
            if j == 0:
                tile = Image.new("RGB", (1090, 8 * 138), "#14232b")
                draw = ImageDraw.Draw(tile)
            x = (j % 2) * 545
            y = (j // 2) * 138
            tile.paste(v, (x + 34, y))
            draw.text((x + 4, y + 52), f"{i + 1:03}", font=font, fill="#ffdda2")
            if j == 15 or i + 1 == len(key):
                tile.save(OUT / f"sheet{i // 16:02}.png")
            stage.update(i + 1, len(key))
    save(OUT / "key.json", key)
    print(len(key), "examples")


if __name__ == "__main__":
    main()
