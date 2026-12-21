"""Draw the development early cases and both held-out cases for inspection."""

import json
import pickle

from PIL import Image, ImageDraw
from spatial import OUT, spec, stereo


def main():
    from display import colors
    from scan import OUT as SOURCE

    image = Image.new("RGB", (1210, 800), "#15182b")
    d = ImageDraw.Draw(image)
    selected = [
        r
        for i in [0, 1]
        for r in json.loads((OUT / f"entries{i}.json").read_text())
        if i or r["timing"] == "before"
    ]
    for j, r in enumerate(selected):
        f = pickle.loads((SOURCE / f"{r['id']}.pkl").read_bytes())
        t = max(0, r["a"][0] - 60)
        stop = r["h"][-1][1] + 60
        y = stereo(f)[t * 160 : stop * 160]
        w = min(1200, len(y) // 130)
        image.paste(colors(spec(y), 44).resize((w, 150)), (0, j * 200 + 30))
        d.text((0, j * 200), str(r["id"]), fill="white")
        for i, (key, c) in enumerate(zip(["g", "h"], ["orange", "cyan"])):
            for a, b, *_ in r[key]:
                top = j * 200 + 8 + 10 * i
                d.rectangle(
                    (
                        (a - t) * 160 * w / len(y),
                        top,
                        (b - t) * 160 * w / len(y),
                        top + 6,
                    ),
                    fill=c,
                )
    image.save(OUT / "check.png")


if __name__ == "__main__":
    main()
