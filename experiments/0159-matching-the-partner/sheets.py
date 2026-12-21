"""Read the first answering interval without displaying the opening pace."""

import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0150-when-does-the-partner-enter"))
from display import ROWS, F, colors, spec, stereo
from timing import marked

OUT = F.DATA / "experiments" / HERE.name


def examples():
    a = [r for r in marked() if r["match"] and r["quality"] == "clear" and r["n"] >= 2]
    random.Random(159).shuffle(a)
    return a


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    rows = examples()
    img = Image.new("RGB", (1220, ((len(rows) + 2) // 3) * 113), "#132327")
    d = ImageDraw.Draw(img, "RGBA")
    font = ImageFont.truetype("DejaVuSans.ttf", 13)
    for i, r in enumerate(rows):
        y = stereo(ROWS[r["rid"]])
        x, z = i % 3 * 406, i // 3 * 113
        a = r["b"] - 10
        clip = y[a * 160 : (a + 180) * 160]
        img.paste(
            colors(spec(clip), 48).resize((round(len(clip) / 80), 89)), (x + 34, z)
        )
        d.text((x + 3, z + 30), str(i + 1), font=font, fill="white")
        for t in range(0, 170, 10):
            u = x + 54 + t * 2
            d.line((u, z, u, z + 90), fill=(251, 200, 100, 220 if not t else 80))
            if t % 20 == 0:
                d.text((u - 8, z + 90), str(t), fill="orange", font=font)
    img.save(OUT / "reply.png")
