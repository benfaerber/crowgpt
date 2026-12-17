"""Contact sheets for looking at the birds: the whole frame at the moment with
every counted bird boxed, and each bird close up over the second and a half before. Nothing after it is drawn.

    data/experiments/0320-do-listeners-react/venv/bin/python \
        experiments/0320-do-listeners-react/sheets.py <name> <moment ids file>
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

from motion import frame_size
from paths import OUT_DIR, load, manifest

TIMES = (-1.5, -1.0, -0.5, 0.0)
CELL = 150
SCENE = 420
MOST_BIRDS = 4


class Sheet:
    def __init__(self, moment: dict, clip: dict, number: int):
        self.moment = moment
        self.clip = clip
        self.number = number
        self.size = frame_size(clip["key"])

    def draw(self) -> np.ndarray:
        frames = [self._frame(self.moment["at"] + shift) for shift in TIMES]
        scene = self._scene(frames[-1])
        rows = [np.hstack([self._close(frame, box) for frame in frames]) for box in self.moment["birds"][:MOST_BIRDS]]
        strip = np.vstack(rows)
        height = max(scene.shape[0], strip.shape[0])
        sheet = np.hstack([self._pad(scene, height), np.full((height, 6, 3), 255, np.uint8), self._pad(strip, height)])
        cv2.putText(sheet, f"#{self.number}", (6, 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)
        return np.vstack([sheet, np.full((8, sheet.shape[1], 3), 255, np.uint8)])

    def _frame(self, at: float) -> np.ndarray:
        width, height = self.size
        command = ["ffmpeg", "-v", "error", "-ss", f"{max(0, at):.3f}", "-i", self.clip["video"], "-frames:v", "1",
                   "-vf", f"scale={width}:{height}", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"]
        raw = subprocess.run(command, capture_output=True, check=False).stdout
        if len(raw) < width * height * 3:
            return np.zeros((height, width, 3), np.uint8)
        return np.frombuffer(raw, np.uint8).reshape(height, width, 3).copy()

    def _scene(self, frame) -> np.ndarray:
        height, width = frame.shape[:2]
        for number, box in enumerate(self.moment["birds"]):
            left, top, right, bottom = (int(v * s) for v, s in zip(box, (width, height, width, height)))
            thick = max(2, width // 320)
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 220, 0) if number < MOST_BIRDS else (0, 160, 255), thick)
            cv2.putText(frame, str(number + 1), (left, max(20, top - 4)), cv2.FONT_HERSHEY_SIMPLEX, width / 700, (0, 255, 255), thick)
        scale = SCENE / max(height, width)
        return cv2.resize(frame, (int(width * scale), int(height * scale)), interpolation=cv2.INTER_AREA)

    @staticmethod
    def _close(frame, box) -> np.ndarray:
        height, width = frame.shape[:2]
        side = 1.5 * max((box[2] - box[0]) * width, (box[3] - box[1]) * height)
        x, y = (box[0] + box[2]) / 2 * width, (box[1] + box[3]) / 2 * height
        patch = cv2.getRectSubPix(frame, (max(8, int(side)),) * 2, (x, y))
        return cv2.resize(patch, (CELL, CELL), interpolation=cv2.INTER_AREA)

    @staticmethod
    def _pad(picture, height) -> np.ndarray:
        return cv2.copyMakeBorder(picture, 0, height - picture.shape[0], 0, 0, cv2.BORDER_CONSTANT)


def main():
    folder = OUT_DIR / "sheets" / sys.argv[1]
    folder.mkdir(parents=True, exist_ok=True)
    wanted = json.loads(Path(sys.argv[2]).read_text())
    moments, clips = {m["id"]: m for m in load("moments.json")}, manifest()
    drawn = [Sheet(moments[name], clips[moments[name]["clip"]], n).draw() for n, name in enumerate(wanted, 1)]
    for page in range(0, len(drawn), 4):
        rows = drawn[page:page + 4]
        width = max(row.shape[1] for row in rows)
        rows = [cv2.copyMakeBorder(row, 0, 0, 0, width - row.shape[1], cv2.BORDER_CONSTANT) for row in rows]
        cv2.imwrite(str(folder / f"page-{page // 4 + 1:02d}.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])


if __name__ == "__main__":
    main()
