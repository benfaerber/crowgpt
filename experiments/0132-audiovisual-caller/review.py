"""Build a local, silent review deck. No scores are read by this script."""
import json
from collections import defaultdict
from hashlib import sha256

import numpy as np
from PIL import Image, ImageDraw

from prepare import HERE, OUT, SIDE, read, dump


def order(events):
    groups = defaultdict(list)
    for event in events:
        if len(event["birds"]) == 2:
            groups[event["up"]].append(event)
    def priority(event):
        return -min(b["size"] for b in event["birds"]), event["id"]
    first = sorted((min(group, key=priority) for group in groups.values()), key=lambda e: e["id"])
    rest = sorted((e for group in groups.values() for e in group if e not in first), key=lambda e: e["id"])
    return first, rest


def build():
    first, rest = order(read(OUT/"events.json"))
    directory = OUT/"blind"
    directory.mkdir(exist_ok=True)
    rows = []
    tile, cols, page = 124, 7, 7
    for i, event in enumerate(first+rest):
        with np.load(OUT/"crops"/(event["id"]+".npz")) as data:
            pixels = data["pixels"]
        tag = f"C{i+1:03d}"
        half = (event["end"]-event["start"])/2
        rows.append(dict(tag=tag, half=round(half, 5)))
        sprite = pixels.transpose(1, 2, 0, 3).reshape(41*SIDE, 2*SIDE)
        Image.fromarray(sprite).save(directory/(tag+".jpg"), quality=94)
        if i >= len(first):
            continue
        if i % page == 0:
            sheet = Image.new("RGB", (cols*tile+54, (tile*2+10)*page), "#152230")
            draw = ImageDraw.Draw(sheet)
        for j, frame in enumerate([10, 15, 18, 20, 22, 25, 30]):
            x, y = j*tile+54, (i % page)*(tile*2+10)
            for k in range(2):
                crop = Image.fromarray(pixels[k, frame]).resize((tile, tile))
                sheet.paste(crop, (x, y+k*tile+5))
                draw.text((6, y+k*tile+47), tag+"\n"+"AB"[k], fill="white")
            if abs(frame-20)/25 <= half:
                draw.rectangle((x, y, x+tile-1, y+4), fill="#ffbd38")
        if i % page == page-1 or i == len(first)-1:
            sheet.save(directory/f"sheet-{i//page:02}.jpg", quality=93)
    ids = [e["id"] for e in first+rest]
    version = sha256("".join(ids).encode()).hexdigest()[:16]
    dump(OUT/"key.json", dict(version=version, primary=len(first), ids=ids))
    template = (HERE/"review.html").read_text()
    config = dict(version=version, primary=len(first), rows=rows)
    (directory/"index.html").write_text(template.replace("/*DATA*/null", json.dumps(config)))
    print(len(first), len(rest), version)


if __name__ == "__main__":
    build()
