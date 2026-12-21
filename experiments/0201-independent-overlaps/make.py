"""Render randomly interleaved anonymous real and control spectrograms."""

import random
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0188-solo-or-duet"))
from duet import F, setup

# isort: split
from display import spec, stereo
from identity import save
from validation import series

OUT = F.DATA / "experiments" / HERE.name


def known():
    return {r["id"]: r for r in F.corpus()}


def build():
    rng = random.Random(201)
    orig, _, _ = series()
    src = known()
    records = sorted(setup()[0] + setup(True)[0], key=lambda r: r["id"])
    data = [
        {"kind": "real", "id": r["id"], "birds": r["birds"], "date": r["date"]}
        for r in records
    ]
    assert len(records) == 71
    controls = []
    for r in sorted(orig, key=lambda r: r["id"]):
        t = [a for a, _ in r["spans"]]
        if len(t) < 2 or len(t) > 5 or min(np.diff(t)) < 30 or max(np.diff(t)) > 110:
            continue
        if sf.info(src[r["id"]]["path"]).channels != 2:
            continue
        controls.append((r, t))
    rng.shuffle(controls)
    first = [t for t in controls if len(t[1]) >= 3][:20]
    used = {r["id"] for r, t in first}
    rest = [q for q in controls if q[0]["id"] not in used]
    for i, (r, t) in enumerate(first + rest[:20]):
        s, b = rng.choice(
            [
                pair
                for pair in rest[36:]
                if pair[0]["date"] != r["date"] and pair[0]["bird"] != r["bird"]
            ]
        )
        k = rng.randrange(2, len(t)) if i < 20 else len(t)
        offset = round((t[k - 1] - t[k - 2]) * rng.uniform(0.35, 0.75))
        offset = min(offset, t[k] - t[k - 1] - 12) if k < len(t) else offset
        u = t[k - 1] + offset
        data.append(
            {
                "kind": "mix",
                "id": r["id"],
                "other": s["id"],
                "a": t,
                "b": [v + u - b[0] for v in b],
                "k": k,
                "offset": u - b[0],
                "balance": [-8, 0, 8, 0][i % 4],
            }
        )
    data.extend({"kind": "solo", "id": r["id"], "a": t} for r, t in rest[20:36])
    rng.shuffle(data)
    return {f"{i + 1:03d}": r for i, r in enumerate(data)}


def sound(src, r):
    x = stereo(src[r["id"]])
    if r["kind"] != "mix":
        return x
    y = stereo(src[r["other"]])
    x = x / np.max(abs(x))
    y = y / np.max(abs(y)) * 10 ** (r["balance"] / 20)
    at = r["offset"] * 160
    g = np.zeros((max(len(x), len(y) + at), 2), np.float32)
    g[: len(x)] += x
    if at < 0:
        g[: len(y) + at] += y[-at:]
    else:
        g[at : at + len(y)] += y
    return g


def view(y):
    z = spec(y[:160000])
    db = 10 * np.log10(np.maximum(gaussian_filter(abs(z) ** 2, (0.68, 0, 1)), 1e-10))
    side = np.tanh((db[:, 0] - db[:, 1]) / 5)
    level = np.max(db, axis=1)
    peak = np.percentile(level, 99.9)
    floor = np.percentile(level, 14)
    cut = max(floor + 3, peak - 58)
    v = np.clip((level - cut) / max(peak - cut, 15), 0, 1) ** 0.88
    color = np.stack([1 + side, 1 - 0.74 * abs(side), 1 - side], axis=-1)
    return Image.fromarray(
        (np.minimum(color * v[:, :, None], 1) * 255)
        .astype("uint8")
        .transpose(1, 0, 2)[::-1]
        .copy()
    )


def main():
    key = build()
    src = known()
    OUT.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype("DejaVuSans.ttf", 12)
    n = 8
    for i, (name, r) in enumerate(key.items()):
        h = 146
        v = i % n * h
        if v == 0:
            sheet = Image.new("RGB", (1040, h * n), "#151923")
            draw = ImageDraw.Draw(sheet, "RGBA")
        y = sound(src, r)
        r["end"] = min(1000, len(y) // 160)
        mat = view(y)
        sheet.paste(mat, (38, v))
        draw.text((4, v + 55), name, font=font, fill="orange")
        for j in range(0, min(1000, mat.width) + 1, 25):
            x = 38 + j
            draw.line(
                (x, v, x, v + 129),
                fill=(217, 218, 230, 82 if j % 100 == 0 else 47 if j % 50 == 0 else 26),
            )
            if j % 50 == 0:
                draw.text(
                    (x - 7, v + 129),
                    str(j),
                    fill=(230, 232, 240, 255 if j % 100 == 0 else 130),
                    font=font,
                )
        if i % n == n - 1 or i == len(key) - 1:
            sheet.save(OUT / f"p{i // n:02}.png")
    save(OUT / "key.json", key)
    print(len(key), "tiles")


if __name__ == "__main__":
    main()
