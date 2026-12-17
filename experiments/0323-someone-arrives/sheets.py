"""Muted frame strips for coding by eye: twelve stamped frames around each
moment, cropped to where the birds are, under a shuffled number. Nothing on a
strip says what the index thought or what was heard.

    data/venvs/video-index/bin/python experiments/0323-someone-arrives/sheets.py arrivals
    data/venvs/video-index/bin/python experiments/0323-someone-arrives/sheets.py raptors
    data/venvs/video-index/bin/python experiments/0323-someone-arrives/sheets.py reread
"""

from __future__ import annotations

import json
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from moments import INDEX_DIR, OUT_DIR, WORKERS, ClipIndex, Run

TILE_W, TILE_H, HEADER = 256, 180, 18
ACROSS, FRAMES = 6, 12
SEED = 323
DECOYS, PER_PERSON, REREAD = 36, 2, 30


@dataclass(frozen=True)
class Layout:
    prefix: str
    step_s: float
    lead_s: float
    per_page: int


LAYOUTS = {"arrivals": Layout("A", 0.4, 2.2, 4), "raptors": Layout("R", 1.0, 6.0, 4),
           "reread": Layout("S", 0.4, 2.2, 4)}


class Crop:
    """The part of the picture the birds are in, the same for every kind of moment."""

    LEAST, MARGIN = 0.42, 0.06

    def __init__(self, index: ClipIndex, start: float, stop: float, animals: bool = False):
        inside = (index.det_frame >= start * index.fps) & (index.det_frame <= stop * index.fps) & (index.det_score >= 0.5)
        if not animals:
            inside &= index.labelled(("bird",))
        boxes = index.det_box[inside]
        if not len(boxes):
            self.box = (0.0, 0.0, 1.0, 1.0)
            return
        left, top = boxes[:, :2].min(axis=0) - self.MARGIN
        right, bottom = boxes[:, 2:].max(axis=0) + self.MARGIN
        self.box = (*self._fit(left, right), *self._fit(top, bottom))
        self.box = (self.box[0], self.box[2], self.box[1], self.box[3])

    def _fit(self, low: float, high: float) -> tuple[float, float]:
        short = max(0.0, self.LEAST - (high - low)) / 2
        low, high = low - short, high + short
        slide = max(0.0, -low) - max(0.0, high - 1)
        return max(0.0, low + slide), min(1.0, high + slide)


class Strip:
    FONT = ImageFont.load_default(size=13)

    def __init__(self, clips: dict[str, dict], layout: Layout):
        self.clips, self.layout = clips, layout

    def draw(self, sheet: dict) -> Image.Image:
        layout = self.layout
        start = sheet["t"] - layout.lead_s
        index = ClipIndex.of(sheet["key"])
        crop = Crop(index, start, start + FRAMES * layout.step_s, animals=layout.prefix == "R")
        page = Image.new("RGB", (TILE_W * ACROSS, HEADER + TILE_H * 2), (20, 20, 20))
        ImageDraw.Draw(page).text((6, 2), sheet["sheet"], fill=(255, 230, 0), font=self.FONT)
        for number in range(FRAMES):
            at = start + number * layout.step_s
            tile = self._frame(sheet["key"], at, crop)
            x, y = (number % ACROSS) * TILE_W, HEADER + (number // ACROSS) * TILE_H
            page.paste(tile, (x + (TILE_W - tile.width) // 2, y + (TILE_H - tile.height) // 2))
            pen = ImageDraw.Draw(page)
            pen.rectangle([x + 2, y + 2, x + 48, y + 18], fill=(0, 0, 0))
            pen.text((x + 5, y + 2), f"{at:.1f}", fill=(255, 255, 255), font=self.FONT)
        return page

    def _frame(self, key: str, at: float, crop: Crop) -> Image.Image:
        video = self.clips[key]["video"]
        raw = subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-ss", f"{max(at, 0):.2f}", "-i", video, "-frames:v", "1",
                              "-vf", "scale='min(1920,iw)':-2", "-f", "image2pipe", "-vcodec", "ppm", "-"],
                             capture_output=True).stdout
        if not raw:
            return Image.new("RGB", (TILE_W - 2, TILE_H - 2), (60, 60, 60))
        from io import BytesIO
        picture = Image.open(BytesIO(raw)).convert("RGB")
        left, top, right, bottom = crop.box
        picture = picture.crop((int(left * picture.width), int(top * picture.height),
                                int(right * picture.width), int(bottom * picture.height)))
        picture.thumbnail((TILE_W - 2, TILE_H - 2), Image.LANCZOS)
        return picture


class Choice:
    """Which moments get a strip. Reads only how many calls surround a
    moment in all, never how many fall on which side."""

    def __init__(self):
        self.draw = random.Random(SEED)

    def arrivals(self) -> list[dict]:
        gate = json.loads((OUT_DIR / "gate.json").read_text())
        twins = json.loads((OUT_DIR / "duplicates.json").read_text())
        passed = [{**row, "uploader": twins["person"][row["uploader"]]} for row in gate
                  if row["passed"] and row["key"] not in twins["dropped"]]
        real = self._capped([row for row in passed if row["kind"] == "arrival"], PER_PERSON)
        decoys = self._capped([row for row in passed if row["kind"] == "pretend"], 1)[:DECOYS]
        return self._numbered(real + decoys, "A")

    def _capped(self, rows: list[dict], most: int) -> list[dict]:
        """At most so many a person: crow-like newcomers first, then those
        seen to move, then large ones."""
        rows = sorted(rows, key=lambda row: (row["corvid"] < 0.3, row["entry"] != "flew", -row["size"], row["key"], row["t"]))
        if rows and rows[0]["kind"] == "pretend":
            self.draw.shuffle(rows)
        taken, kept = {}, []
        for row in rows:
            mine = taken.setdefault(row["uploader"], [])
            if len(mine) < most and all(row["key"] != other["key"] or abs(row["t"] - other["t"]) >= 20 for other in mine):
                mine.append(row)
                kept.append(row)
        return kept

    def raptors(self) -> list[dict]:
        survey = json.loads((INDEX_DIR / "survey.json").read_text())
        rows = [{"key": row["key"], "uploader": row["uploader"], "kind": "raptor", "t": row["raptor_enters"],
                 "seconds": row["seconds"]} for row in survey if row["raptor_enters"] is not None]
        return self._numbered(rows, "R")

    def reread(self) -> list[dict]:
        read = json.loads((OUT_DIR / "sheet_key-arrivals.json").read_text())
        again = [{**row, "first": row["sheet"]} for row in self.draw.sample(read, REREAD)]
        return self._numbered([{k: v for k, v in row.items() if k != "sheet"} for row in again], "S")

    def _numbered(self, rows: list[dict], prefix: str) -> list[dict]:
        self.draw.shuffle(rows)
        return [{"sheet": f"{prefix}{number:03d}", **row} for number, row in enumerate(rows, start=1)]


class Book:
    def __init__(self, name: str):
        self.name, self.layout = name, LAYOUTS[name]
        self.folder = OUT_DIR / f"sheets-{name}"
        self.strip = Strip({c["key"]: c for c in json.loads((INDEX_DIR / "manifest.json").read_text())}, self.layout)

    def render(self, sheets: list[dict]):
        self.folder.mkdir(parents=True, exist_ok=True)
        size = self.layout.per_page
        pages = [sheets[at:at + size] for at in range(0, len(sheets), size)]
        run = Run(f"0323 — strips for {self.name}", stages=["render"])
        with run.stage("render") as stage, ThreadPoolExecutor(WORKERS) as pool:
            for done, _ in enumerate(pool.map(self._page, enumerate(pages, start=1)), start=1):
                if done % 5 == 0 or done == len(pages):
                    stage.update(done, total=len(pages))
        (OUT_DIR / f"sheet_key-{self.name}.json").write_text(json.dumps(sheets, indent=1) + "\n")
        print(len(sheets), "sheets on", len(pages), "pages")

    def _page(self, numbered: tuple[int, list[dict]]):
        number, sheets = numbered
        strips = [self.strip.draw(sheet) for sheet in sheets]
        page = Image.new("RGB", (strips[0].width, sum(s.height for s in strips)))
        top = 0
        for strip in strips:
            page.paste(strip, (0, top))
            top += strip.height
        page.save(self.folder / f"page-{number:03d}.jpg", quality=88)


if __name__ == "__main__":
    name = sys.argv[1]
    Book(name).render(getattr(Choice(), name)())
