"""Contact sheets for blind coding: sixteen frames around each candidate
moment, the followed bird boxed, under a shuffled number that says nothing
about what the index thought happened there.

    data/venvs/video-index/bin/python experiments/0130-takeoff-within-clip/sheets.py
"""

from __future__ import annotations

import json
import random
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass

import numpy as np
from PIL import Image, ImageDraw

from candidates import DATA_DIR, OUT_DIR, REPO, Candidates
from tracks import ClipIndex

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

MANIFEST = DATA_DIR / "experiments" / "0129-dense-video-index" / "manifest.json"
SHEETS_DIR = OUT_DIR / "sheets"
SEED = 130
REACH_S = 10.0
GUARD_S = 0.5
PER_CLIP, PER_UPLOADER = 2, 3
MOST_LANDINGS, MOST_DECOYS = 150, 60
TILES, STEP_S, LEAD_S = 16, 0.4, 3.2
TILE = 384
HEADER = 30


@dataclass
class Sheet:
    sheet: str
    key: str
    uploader: str
    kind: str
    t: float
    most_birds: int


class Heard:
    """Which moments have a whole caw on both sides, from the audio pass."""

    def __init__(self):
        heard = json.loads((OUT_DIR / "caws.json").read_text())
        self.caws = {key: [caw for caw in row["caws"] if not caw["touches_edge"]] for key, row in heard.items()}

    def either_side(self, key: str, t: float) -> bool:
        caws = self.caws.get(key, [])
        before = any(t - REACH_S <= caw["onset"] and caw["offset"] <= t - GUARD_S for caw in caws)
        after = any(t + GUARD_S <= caw["onset"] and caw["offset"] <= t + REACH_S for caw in caws)
        return before and after


class Selection:
    def __init__(self, candidates: Candidates, heard: Heard):
        self.candidates = candidates
        self.heard = heard
        self.shuffle = random.Random(SEED)

    def sheets(self) -> list[tuple[Sheet, list]]:
        chosen = self._events("takeoff")
        chosen += self._capped(self._events("landing"), MOST_LANDINGS)
        chosen += self._capped(self._decoys(), MOST_DECOYS)
        self.shuffle.shuffle(chosen)
        return [(Sheet(f"S{number:03d}", clip["key"], clip["uploader"], moment["kind"], moment["t"],
                       clip["most_birds"]), moment["trail"])
                for number, (clip, moment) in enumerate(chosen, start=1)]

    def _events(self, kind: str) -> list[tuple[dict, dict]]:
        per_uploader, chosen = Counter(), []
        for clip in sorted(self.candidates.with_events, key=lambda clip: clip["key"]):
            heard = [moment for moment in clip["events"]
                     if moment["kind"] == kind and self.heard.either_side(clip["key"], moment["t"])]
            for moment in heard[:PER_CLIP]:
                if per_uploader[clip["uploader"]] < PER_UPLOADER:
                    per_uploader[clip["uploader"]] += 1
                    chosen.append((clip, moment))
        return chosen

    def _decoys(self) -> list[tuple[dict, dict]]:
        seen, chosen = set(), []
        for clip in sorted(self.candidates.controls, key=lambda clip: clip["key"]):
            if clip["decoy"] and clip["uploader"] not in seen:
                seen.add(clip["uploader"])
                chosen.append((clip, clip["decoy"]))
        return chosen

    def _capped(self, moments: list, most: int) -> list:
        self.shuffle.shuffle(moments)
        return moments[:most]


class Renderer:
    def __init__(self, folder=SHEETS_DIR):
        self.folder = folder
        self.clips = {clip["key"]: clip for clip in json.loads(MANIFEST.read_text())}

    def render(self, sheet: Sheet, trail: list):
        start = sheet.t - LEAD_S
        frames = self._frames(self.clips[sheet.key]["video"], start)
        page = Image.new("RGB", (TILE * 4, HEADER + TILE * 4), (16, 16, 16))
        ImageDraw.Draw(page).text((10, 8), sheet.sheet, fill=(240, 240, 240))
        for number, frame in enumerate(frames):
            at = start + number * STEP_S
            tile = frame.copy()
            self._mark(tile, sheet.key, trail, at)
            pen = ImageDraw.Draw(tile)
            pen.rectangle([4, 4, 64, 22], fill=(0, 0, 0))
            pen.text((8, 7), f"{at:5.1f}s", fill=(255, 255, 255))
            page.paste(tile, ((number % 4) * TILE, HEADER + (number // 4) * TILE))
        page.save(self.folder / f"{sheet.sheet}.png")

    @staticmethod
    def _frames(video: str, start: float) -> list[Image.Image]:
        side = TILE
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{max(start, 0):.2f}", "-i", video, "-t", f"{TILES * STEP_S:.2f}",
             "-vf", f"fps={1 / STEP_S},scale={side}:{side}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                    f"pad={side}:{side}:(ow-iw)/2:(oh-ih)/2:black",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            capture_output=True).stdout
        count = len(raw) // (side * side * 3)
        stack = np.frombuffer(raw[:count * side * side * 3], dtype=np.uint8).reshape(count, side, side, 3)
        frames = [Image.fromarray(frame) for frame in stack[:TILES]]
        return frames + [Image.new("RGB", (side, side), (40, 40, 40))] * (TILES - len(frames))

    def _mark(self, tile: Image.Image, key: str, trail: list, at: float):
        near = min(trail, key=lambda row: abs(row[0] - at), default=None)
        if near is None or abs(near[0] - at) > 0.25:
            return
        left, top, width, height = self._picture(key)
        x0, y0, x1, y1 = near[1:]
        box = [left + x0 * width - 4, top + y0 * height - 4, left + x1 * width + 4, top + y1 * height + 4]
        ImageDraw.Draw(tile).rectangle(box, outline=(255, 220, 0), width=2)

    @staticmethod
    def _picture(key: str) -> tuple[float, float, float, float]:
        """Where the video sits inside its padded tile."""
        aspect = ClipIndex.of(key).aspect
        width, height = (TILE, TILE / aspect) if aspect >= 1 else (TILE * aspect, TILE)
        return (TILE - width) / 2, (TILE - height) / 2, width, height


def main():
    chosen = Selection(Candidates.load(), Heard()).sheets()
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    renderer = Renderer()
    run = Run("0130 — contact sheets for blind coding", stages=["render"])
    with run.stage("render") as stage, ThreadPoolExecutor(16) as pool:
        stage.update(0, total=len(chosen))
        for done, _ in enumerate(pool.map(lambda pair: renderer.render(*pair), chosen), start=1):
            if done % 20 == 0 or done == len(chosen):
                stage.update(done, total=len(chosen))
    (OUT_DIR / "sheet_key.json").write_text(json.dumps([asdict(sheet) for sheet, _ in chosen], indent=1) + "\n")
    kinds = Counter(sheet.kind for sheet, _ in chosen)
    uploaders = {kind: len({s.uploader for s, _ in chosen if s.kind == kind}) for kind in kinds}
    print({kind: f"{count} sheets, {uploaders[kind]} uploaders" for kind, count in kinds.items()})


if __name__ == "__main__":
    main()
