"""Draws the events the auditor looked at: each counted bird from a second before
the call to 0.9 s after it, and the sound around the call. Nothing drawn here is
committed.

    cd experiments/0320-do-listeners-react/audit
    ../../../data/experiments/0320-do-listeners-react/venv/bin/python look.py birds
    ../../../crowgpt/.venv/bin/python look.py sounds
"""

from __future__ import annotations

import json
import subprocess
import sys

import numpy as np

from cached import CACHE, CLIPS, cached

FOLDER = CACHE / "audit"
TIMES = (-1.0, -0.4, 0.0, 0.3, 0.6, 0.9)
CELL, SCENE, MOST_BIRDS = 170, 560, 4


class Event:
    def __init__(self, number: int, row: dict, clip: dict):
        self.number, self.row, self.clip = number, row, clip

    def strip(self) -> np.ndarray:
        import cv2

        frames = [self._frame(self.row["at"] + shift) for shift in TIMES]
        rows = [np.hstack([self._close(frame, box) for frame in frames]) for box in self.row["birds"][:MOST_BIRDS]]
        scene, close = self._scene(frames[2]), np.vstack(rows)
        height = max(len(scene), len(close))
        sheet = np.hstack([cv2.copyMakeBorder(part, 0, height - len(part) + 8, 0, 0, cv2.BORDER_CONSTANT)
                           for part in (scene, close)])
        cv2.putText(sheet, f"#{self.number}", (6, height - 8), 0, 1, (255, 255, 0), 2)
        return sheet

    def _frame(self, at: float) -> np.ndarray:
        import cv2

        command = ["ffmpeg", "-v", "error", "-ss", f"{max(0, at):.3f}", "-i", self.clip["video"], "-frames:v", "1",
                   "-f", "image2pipe", "-c:v", "png", "-"]
        picture = subprocess.run(command, capture_output=True, check=False).stdout
        return cv2.imdecode(np.frombuffer(picture, np.uint8), cv2.IMREAD_COLOR)

    def _scene(self, frame: np.ndarray) -> np.ndarray:
        import cv2

        scale = SCENE / max(frame.shape[:2])
        small = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        sides = np.array([small.shape[1], small.shape[0]] * 2)
        for colour, boxes in (((0, 140, 255), self.row["others"]), ((0, 230, 0), self.row["birds"])):
            for box in boxes:
                left, top, right, bottom = (np.array(box) * sides).astype(int).tolist()
                cv2.rectangle(small, (left, top), (right, bottom), colour, 2)
        return cv2.copyMakeBorder(small, 0, 0, 0, SCENE - small.shape[1], cv2.BORDER_CONSTANT)

    @staticmethod
    def _close(frame: np.ndarray, box) -> np.ndarray:
        import cv2

        height, width = frame.shape[:2]
        side = max(8, int(1.35 * max((box[2] - box[0]) * width, (box[3] - box[1]) * height)))
        middle = (box[0] + box[2]) / 2 * width, (box[1] + box[3]) / 2 * height
        return cv2.resize(cv2.getRectSubPix(frame, (side, side), middle), (CELL, CELL), interpolation=cv2.INTER_AREA)

    def sound(self, rate: int = 24000) -> np.ndarray:
        command = ["ffmpeg", "-v", "error", "-i", self.clip["audio"], "-t", "300", "-vn", "-ac", "1", "-ar", str(rate),
                   "-f", "f32le", "-"]
        audio = np.frombuffer(subprocess.run(command, capture_output=True, check=False).stdout, np.float32)
        return audio[max(0, int((self.row["at"] - 3.2) * rate)):int((self.row["at"] + 1.8) * rate)]


def events() -> list[Event]:
    moments = {row["id"]: row for row in cached("moments.json")}
    clips = {row["key"]: row for row in json.loads(CLIPS.read_text())}
    wanted = json.loads((FOLDER / "looked_ids.json").read_text())
    return [Event(n, moments[name], clips[moments[name]["clip"]]) for n, name in enumerate(wanted, 1)]


def birds():
    import cv2

    strips = [event.strip() for event in events()]
    for page in range(0, len(strips), 3):
        cv2.imwrite(str(FOLDER / f"page{page // 3 + 1:02d}.jpg"), np.vstack(strips[page:page + 3]))


def sounds():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(6, 5, figsize=(21, 18))
    for axis, event in zip(axes.ravel(), events()):
        axis.specgram(event.sound() + 1e-7, NFFT=512, noverlap=384, Fs=24000, cmap="magma", vmin=-130)
        axis.axvline(3.2, color="cyan", lw=0.8)
        axis.set(title=f"#{event.number}", ylim=(0, 8000))
    figure.tight_layout()
    figure.savefig(FOLDER / "spec.png", dpi=72)


if __name__ == "__main__":
    {"birds": birds, "sounds": sounds}[sys.argv[1]]()
