"""Local audit sheet. Red and blue markers indicate estimated stream onsets."""

import json
import sys

from beat import HERE, OUT
from catalog import INPUT, read
from PIL import Image, ImageDraw
from spatial import stereo

sys.path.insert(0, str(HERE.parent / "0201-independent-overlaps"))
from make import view


def render():
    cases = []
    for tag in ["main0", "main1", "other0", "other1"]:
        g = json.loads((OUT / f"{tag}.json").read_text())
        ids = set()
        for r in sorted(g, key=lambda v: (-v["consecutive"], v["gap"])):
            if r["id"] in ids or r["consecutive"] < 3:
                continue
            ids.add(r["id"])
            cases.append((tag, r))
    for n in range(0, len(cases), 8):
        sheet = Image.new("RGB", (1090, 8 * 152), "#18191e")
        draw = ImageDraw.Draw(sheet)
        for i, (tag, r) in enumerate(cases[n : n + 8]):
            x = stereo(read(INPUT / f"{r['id']}.pkl"))
            t = max(0, min(r["a"][0], r["b"][0]) - 120)
            y = 152 * i
            draw.text(
                (4, y + 34),
                f"{tag}\n{n + i:02} / {r['consecutive']}\n{round(r['gap'])} ms",
                fill="white",
            )
            sheet.paste(view(x[t * 160 :]), (80, y + 5))
            for ch, color, h in [("a", "#ff764a", 3), ("b", "#51d4ff", 143)]:
                for u in r[ch]:
                    a = 80 + u - t
                    draw.line((a, y + h - 3, a, y + h + 3), fill=color, width=3)
        sheet.save(OUT / f"best-{n // 8}.png")
    print(len(cases), "cases")


if __name__ == "__main__":
    render()
