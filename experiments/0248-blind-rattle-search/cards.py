"""Randomize the three-second panels before reading anything about each file."""

import hashlib
import json
import pickle
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0229-archive-voices"))
from bank import OUT as SOURCE
from bank import F, audio, catalog, index

# isort: split
from distinct import graph, rows
from sheets import image

OUT = SOURCE.parent / HERE.name
PER = 16


def cases():
    score = pickle.loads((SOURCE / "rattle.pkl").read_bytes())
    reviewed = rows()
    exclude = {r["id"] for r in reviewed} | set.union(*graph())
    high = [
        r
        for r in index()
        if r["species"] == "american-crow"
        and not r["trains"]
        and r["id"] not in exclude
        and max(score[r["id"]]["y"]) > 6
    ]
    assert len(high) == 177
    rng = random.Random(248)
    key = []
    for r in high:
        n = r["id"]
        z = score[n]
        t = z["t"]
        j = np.argmax(z["y"])
        key.append({"id": n, "s": float(t[j]), "kind": "peak"})
        choices = np.flatnonzero(abs(t - t[j]) >= 3 - 1e-6)
        if len(choices):
            q = choices[np.argmin(abs(z["db"][choices] - z["db"][j]))]
            key.append({"id": n, "s": float(t[q]), "kind": "comparison"})
    old = [r for r in reviewed if r["kind"] == "candidate" and r["grade"] in "RX"]
    chosen = rng.sample([r["id"] for r in old if r["grade"] == "R"], 30)
    for r in old:
        n = r["id"]
        z = score[n]
        at = float(z["t"][np.argmax(z["y"])])
        key.append({"id": n, "s": at, "kind": "old"})
        if n in chosen:
            a = (r["train"]["first"] + r["train"]["last"]) * 0.001
            begin = max(0, min(r["duration"] - 3, a - 1.5))
            if abs(at - begin) > 1 / 16000:
                key.append({"id": n, "s": begin, "kind": "center"})
    rng.shuffle(key)
    for i, r in enumerate(key, 1):
        r.update(no=i, reverse=bool(rng.getrandbits(1)))
    return key


def digest(key):
    return hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()


def view(r):
    y = audio(SRC[r["id"]])
    i = round(r["s"] * 16000)
    x = y[i : i + 48000]
    x = np.pad(x, (0, 48000 - len(x)))
    return image(x[::-1] if r["reverse"] else x)


def main():
    global SRC
    OUT.mkdir(exist_ok=True, parents=True)
    SRC = {r["id"]: r for r in catalog()}
    key = cases()
    print(len(key), digest(key), flush=True)
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 13)
    with (
        F.Run("0248 anonymous rattle panels", ["render"]).stage("render") as stage,
        ProcessPoolExecutor(4) as pool,
    ):
        for i, img in enumerate(pool.map(view, key)):
            j = i % PER
            if j == 0:
                tile = Image.new("RGB", (1600, 8 * 152), "#15232b")
                draw = ImageDraw.Draw(tile)
            x = (j % 2) * 800
            y = (j // 2) * 152
            tile.paste(img, (x + 40, y))
            draw.text((x + 4, y + 52), f"{i + 1:03}", font=font, fill="#ffdda2")
            for t in range(31):
                p = x + 40 + 25 * t
                draw.line(
                    (p, y + 132, p, y + (139 if t % 5 == 0 else 135)), fill="#a7a38c"
                )
            if j == PER - 1 or i + 1 == len(key):
                tile.save(OUT / f"page-{i // PER + 1:02}.png")
                stage.update(i + 1, len(key))
    (OUT / "key.json").write_text(json.dumps(key))


if __name__ == "__main__":
    main()
