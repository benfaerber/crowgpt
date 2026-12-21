"""Inspect paired muted moments, independent of the variability score."""

import hashlib
import json
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / d) for d in ["0156-solo-and-exchange", "0129-dense-video-index"]
]
from common import DATA, scan
from corpus import Corpus
from tracks import Camera, ClipIndex, Tracker

OUT = DATA / HERE.name
AUDIO = DATA / "0126-video-summon-call"


def key(r):
    return hashlib.sha256(("157-" + r).encode()).hexdigest()


def candidates(rows):
    groups = defaultdict(lambda: [[], []])
    for r in rows:
        if r["condition"] is not None:
            groups[r["rid"]][r["condition"]].append(r)
    for rid in sorted(groups, key=key):
        x, y = groups[rid]
        if not x or not y:
            continue
        pairs = [(a, b) for a in x for b in y]

        def rank(pair):
            a, b = sorted(pair, key=lambda r: r["start"])
            return (
                a["stop"] > b["start"],
                abs(b["start"] - a["stop"]),
                abs(a["level"] - b["level"]),
            )

        a, b = min(pairs, key=rank)
        yield sorted([a, b], key=lambda r: r["start"])


def frame(path, t):
    raw = subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-nostdin",
            "-threads",
            "1",
            "-ss",
            f"{t:.3f}",
            "-i",
            path,
            "-filter_threads",
            "1",
            "-frames:v",
            "1",
            "-vf",
            "scale=226:132:force_original_aspect_ratio=decrease,pad=226:132:(ow-iw)/2:(oh-ih)/2",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=False,
        timeout=20,
    )
    if len(raw.stdout) != 226 * 132 * 3:
        return Image.new("RGB", (226, 132))
    return Image.frombytes("RGB", (226, 132), raw.stdout)


def sheet(item):
    i, (a, b) = item
    clip = clips[a["rid"]]
    img = Image.new("RGB", (1416, 137), "#15222a")
    d = ImageDraw.Draw(img)
    d.text(
        (2, 45), str(i + 1), fill="white", font=ImageFont.truetype("DejaVuSans.ttf", 19)
    )
    s = ClipIndex.of(clip.key)
    tracks = Tracker(0.6, 3).tracks(s)
    common = set(range(len(tracks)))
    sizes = []
    for j, r in enumerate([a, b]):
        first, last = s.span(r["start"], r["stop"])
        present = {
            n
            for n, t in enumerate(tracks)
            if np.mean(t.within(first, last)) * len(t.frames) >= 0.55 * (last - first)
        }
        common &= present
        sizes.append(
            max(
                [
                    float(np.median(t.sizes()[t.within(first, last)]))
                    for n, t in enumerate(tracks)
                    if n in present
                ]
                or [0]
            )
        )
        for k, u in enumerate([0.1, 0.5, 0.9]):
            t = r["start"] * (1 - u) + r["stop"] * u
            img.paste(frame(clip.video, t), (35 + j * 692 + k * 228, 0))
    l, h = s.span(a["start"], b["stop"])
    return img, {
        "common": bool(common),
        "cut": bool(s.cuts[l:h].any()),
        "travel": float(Camera(s).travel(l, h)),
        "sizes": sizes,
    }


def main():
    global clips
    corpus = Corpus.load()
    clips = {
        r["key"]: corpus.by_video[r["video"]]
        for r in json.loads((AUDIO / "manifest.json").read_text())
        if r["video"] in corpus.by_video
    }
    pairs = list(candidates(json.loads((OUT / "observations.json").read_text())))
    result = []
    with (
        scan.Run("0157 muted frames", ["inspect"]).stage("inspect") as stage,
        ProcessPoolExecutor(7) as pool,
    ):
        for i, (img, meta) in enumerate(pool.map(sheet, enumerate(pairs))):
            if i % 8 == 0:
                page = Image.new("RGB", (1416, 137 * min(8, len(pairs) - i)))
            page.paste(img, (0, 137 * (i % 8)))
            result.append(meta)
            if i % 8 == 7 or i + 1 == len(pairs):
                page.save(OUT / f"panel{i // 8}.jpg", quality=89)
            stage.update(i + 1, len(pairs))
    (OUT / "tracks.json").write_text(json.dumps(result))


if __name__ == "__main__":
    main()
