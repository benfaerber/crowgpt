"""Compare high- and low-octave choices in a reproducible diagnostic panel."""

import numpy as np
from notes import OUT, SR, load, read, rows
from PIL import Image, ImageDraw, ImageFont

# isort: split
from panels import spectrogram


def sample(g):
    src = {r["id"]: r for r in rows()}
    for label, age, ratio in [
        ("beg", "juvenile", 1),
        ("beg", "juvenile", 2),
        ("call", "juvenile", 2),
        ("call", "adult", 2),
    ]:
        used = set()
        a = []
        for r in g:
            if r["label"] != label or r["age"] != age or r["bird"] in used:
                continue
            d = r["d"]
            if len(d["start"]) != r["count"]:
                continue
            v = np.flatnonzero(abs(d["free"] / d["pitch"] - ratio) < 0.08)
            if not len(v):
                continue
            i = v[0]
            name = f"{age} {label}    {d['pitch'][i]:.0f} / {d['free'][i]:.0f} Hz"
            y = read(src[r["id"]], SR)
            at = round(0.5 * (d["start"][i] + d["end"][i]) * SR)
            z = np.pad(y, SR)[at + SR * 3 // 5 : at + SR * 7 // 5]
            z = z / (np.max(abs(z)) + 0.0000001)
            a.append((z, name))
            used.add(r["bird"])
            if len(used) == 4:
                break
        yield a


def main():
    canvas = Image.new("RGB", (1400, 1140), "#111722")
    font = ImageFont.truetype("DejaVuSans.ttf", 15)
    d = ImageDraw.Draw(canvas)
    for i, a in enumerate(sample(load())):
        for j, (z, label) in enumerate(a):
            left, top = 350 * j, 285 * i
            d.text((left + 8, top + 3), label, font=font, fill="#ffddbb")
            canvas.paste(spectrogram(z, 313, 250, 5000, -18), (left + 31, top + 24))
            for tick in range(1, 5):
                y = round(top + 274 - 50 * tick)
                d.text((left + 2, y - 10), str(tick) + "k", font=font, fill="#c5cdd2")
                d.line((left + 24, y, left + 34, y), fill="#edd8a5")
    canvas.save(OUT / "notes.png")


if __name__ == "__main__":
    main()
