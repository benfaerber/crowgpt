"""Local inspection of held-out near-simultaneous and alternating detections."""

import json
import sys

from copies import HERE, OUT, SCAN, sound
from PIL import Image, ImageDraw

sys.path.insert(0, str(HERE.parent / "0201-independent-overlaps"))
from make import view


def cases():
    used = set()
    selected = []
    g = json.loads((SCAN / "natural1.json").read_text())["overlaps"]
    for mode in ("sync", "middle"):

        def key(z, mode=mode):
            if mode == "sync":
                return -sum(min(abs(b - a) for a in z["a"]) <= 6 for b in z["b"])
            return -z["consecutive"]

        for r in sorted(g, key=key):
            if r["who"] in used:
                continue
            used.add(r["who"])
            selected.append(r)
            if len(selected) % 6 == 0:
                break
    return selected


def main():
    sheet = Image.new("RGB", (820, 12 * 119), "#15211e")
    draw = ImageDraw.Draw(sheet)
    for i, r in enumerate(cases()):
        y = sound(r)
        t = max(0, max(r["a"][0], r["b"][0]) - 55)
        x = t + r["start"]
        mat = view(y[x * 160 : (x + 740) * 160])
        v = i * 119
        sheet.paste(mat.resize((mat.width, 105)), (63, v + 7))
        draw.text(
            (2, v + 40),
            str(i + 1) + "\n" + r["species"].split("-")[0][:7],
            fill="white",
        )
        for side, h, c in [("a", 4, "#ffc193"), ("b", 114, "#68edc0")]:
            for a in r[side]:
                if t <= a < t + 740:
                    draw.line(
                        (63 + a - t, v + h - 3, 63 + a - t, v + h + 3), fill=c, width=3
                    )
    sheet.save(OUT / "audit.png")


if __name__ == "__main__":
    main()
