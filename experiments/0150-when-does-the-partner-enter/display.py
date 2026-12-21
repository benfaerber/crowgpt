"""Prepare anonymous spectrogram sheets before scoring. Times in seconds."""

import json
import random
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import soxr
from PIL import Image, ImageDraw, ImageFont
from scipy.fft import rfft
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0139-named-crows"))
import features as F

OUT = F.DATA / "experiments" / HERE.name
CASES = json.loads((HERE / "cases.json").read_text())
ids = list(map(int, CASES["pair"] | CASES["additional"]))
random.Random(150).shuffle(ids)
KEY = {f"{i:02d}": rid for i, rid in enumerate(ids, 1)}
ROWS = {r["id"]: r for r in F.corpus() if r["id"] in ids}


def stereo(row):
    y, sr = sf.read(row["path"], dtype="float32", always_2d=True)
    return soxr.resample(y, sr, 16000)


def spec(y):
    x = np.lib.stride_tricks.sliding_window_view(
        np.pad(y, ((256, 256), (0, 0))), 512, axis=0
    )[::160]
    return rfft(x * np.hanning(512).astype("f"), axis=-1)[:, :, 10:145]


def colors(z, span=38):
    power = gaussian_filter(abs(z) ** 2, (1, 0, 0.8))
    db = 10 * np.log10(power + 1e-12)
    side = np.tanh((db[:, 0] - db[:, -1]) / 6)
    level = db.max(axis=1)
    brightness = np.clip(
        (level - np.percentile(level, 99.95) + span) / (span + 2), 0, 1
    )
    rgb = np.stack([1 + side, 1 - 0.75 * abs(side), 1 - side], axis=-1)
    return Image.fromarray(
        (255 * np.minimum(rgb, 1) * brightness[:, :, None])
        .astype("uint8")
        .transpose(1, 0, 2)[::-1]
        .copy()
    )


def panel(name, depth=False):
    y = stereo(ROWS[KEY[name]])
    secs = min(75 if depth else 12, int(np.ceil(len(y) / 16000)))
    width = 1200
    im = Image.new("RGB", (width + 50, 160), "#131725")
    im.paste(
        colors(spec(y[: secs * 16000]), 62 if depth else 38).resize(
            (int(min(secs, len(y) / 16000) * width / secs), 135)
        ),
        (42, 0),
    )
    d = ImageDraw.Draw(im, "RGBA")
    font = ImageFont.truetype("DejaVuSans.ttf", 14)
    d.text((4, 53), name, fill="orange", font=font)
    d.text((0, 90), f"{len(y) / 16000:.1f}", fill="white", font=font)
    for i in range(secs * 4 + 1):
        x = 42 + i * width / (4 * secs)
        d.line((x, 0, x, 135), fill=(140, 175, 255, 95 if i % 2 == 0 else 40))
        if i % (2 if secs < 20 else 8) == 0:
            d.text((x - 9, 136), f"{i / 4:g}", fill="white", font=font)
    return im


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    for page in range(16):
        img = Image.new("RGB", (1250, 1280))
        for i, name in enumerate(list(KEY)[8 * (page % 8) : 8 * (page % 8) + 8]):
            img.paste(panel(name, page >= 8), (0, i * 160))
        img.save(OUT / f"page{page}.png")
