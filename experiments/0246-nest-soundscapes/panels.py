"""Render spectrograms with reference scores in seconds from file start."""

import numpy as np
from calls import OUT, SR, project
from nest import channel
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import stft

COLORS = [
    [10, 14, 27],
    [20, 42, 76],
    [36, 99, 134],
    [99, 179, 147],
    [238, 200, 103],
    [254, 237, 173],
    [255, 248, 231],
]
PALETTE = np.stack(
    [
        np.interp(np.arange(256), np.linspace(0, 255, len(COLORS)), c)
        for c in zip(*COLORS, strict=True)
    ],
    axis=1,
).astype("uint8")
TRACES = {
    "reviewed": (-4, 5, "#feac35"),
    "any_crow": (-4, 6, "#7ad1d4"),
    "adult": (-4, 3, "#ff6b9d"),
    "level": (-55, -20, "#b7babc"),
}


def spectrogram(x, width, h, top=6000, db=-48):
    freq, _, y = stft(x, fs=SR, nperseg=1200, noverlap=1056, nfft=1536)
    y = 20 * np.log10(1e-8 + abs(y[freq <= top]))
    y = np.clip((y - db + 38) * 255 / 44, 0, 255).astype("uint8")
    img = Image.fromarray(PALETTE[y[::-1]])
    return img.resize((width, h), resample=Image.Resampling.BILINEAR)


def render(
    k,
    starts,
    duration=15,
    name="dev",
    width=1440,
    h=150,
    db=-48,
    top=6000,
    traces=TRACES,
):
    r = project(k)
    a = np.load(channel(k), mmap_mode="r")
    step = h + 84
    panel = Image.new("RGB", (width, len(starts) * step + 22), "#111722")
    draw = ImageDraw.Draw(panel)
    font = ImageFont.truetype("DejaVuSans.ttf", 13)
    for j, (key, (_, _, c)) in enumerate(traces.items()):
        draw.text((j * 150, 2), key, fill=c, font=font)
    for j, start in enumerate(starts):
        y = j * step + 22
        i0 = round(start * SR)
        n = round(duration * SR)
        x = a[max(i0, 0) : i0 + n]
        x = np.pad(x, (max(-i0, 0), max(0, n - len(x) - max(-i0, 0))))
        panel.paste(spectrogram(x, width, h, top, db), (0, y))
        m = (r["t"] >= start) & (r["t"] < start + duration)
        ticks = np.arange(int(np.ceil(start)), start + duration)
        for tick in ticks:
            p = round((tick - start) * width / duration)
            draw.line((p, y + h, p, y + h + 60), fill="#405166")
            if width / duration >= 45 or tick % 5 == 0:
                draw.text((p, y + h + 61), str(tick), fill="#ecf1fc", font=font)
        for key, (lo, hi, c) in reversed(list(traces.items())):
            xx = (r["t"][m] - start) * width / duration
            yy = y + h + 60 - 58 * np.clip((r[key][m] - lo) / (hi - lo), 0, 1)
            draw.line(list(zip(xx, yy, strict=True)), fill=c, width=2)
    dest = OUT / f"{name}.png"
    panel.save(dest)
    return dest
