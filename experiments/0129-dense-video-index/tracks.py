"""From a clip's detections to the birds in it, without opening the video.

`ClipIndex` is one file `index.py` wrote. `Tracker` joins its detections into
tracks, undoing the camera's own movement first so a pan is not read as every
bird flying sideways. A track is one animal for as long as it stays in shot.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from corpus import OUT_DIR


class ClipIndex:
    def __init__(self, path: Path):
        with np.load(path) as stored:
            self.meta = json.loads(str(stored["meta"]))
            self.motion = stored["motion"]
            self.det_frame = stored["det_frame"]
            self.det_box = stored["det_box"].astype(np.float32)
            self.det_score = stored["det_score"].astype(np.float32)
            self.det_label = stored["det_label"]
            self.crop_det = stored["crop_det"]
            self.crop_general = stored["crop_general"].astype(np.float32)
            self.crop_taxonomic = stored["crop_taxonomic"].astype(np.float32)
            self.scene_frame = stored["scene_frame"]
            self.scene_general = stored["scene_general"].astype(np.float32)
        self.fps = self.meta["fps"]
        self.classes = self.meta["classes"]
        self.frames = len(self.motion)

    @classmethod
    def of(cls, key: str, folder: str = "index") -> "ClipIndex | None":
        path = OUT_DIR / folder / f"{key}.npz"
        return cls(path) if path.exists() else None

    @property
    def readable(self) -> bool:
        return not self.meta["error"] and self.frames > 0

    @cached_property
    def aspect(self) -> float:
        return self.meta["width"] / max(self.meta["height"], 1)

    def span(self, start_s: float, end_s: float) -> tuple[int, int]:
        return max(0, int(start_s * self.fps)), min(self.frames, int(np.ceil(end_s * self.fps)) + 1)

    def labelled(self, names: tuple[str, ...]) -> np.ndarray:
        wanted = [self.classes.index(name) for name in names if name in self.classes]
        return np.isin(self.det_label, wanted)

    @cached_property
    def cuts(self) -> np.ndarray:
        """Frames where the picture stopped being the one before it."""
        return (self.motion[:, 2] < Camera.CUT_PEAK) & (self.motion[:, 3] > Camera.CUT_DIFFERENCE)


class Camera:
    CUT_PEAK = 0.05
    CUT_DIFFERENCE = 0.12
    TRUSTED_PEAK = 0.08

    def __init__(self, index: ClipIndex):
        trusted = index.motion[:, 2] >= self.TRUSTED_PEAK
        self.shift = np.where(trusted[:, None], index.motion[:, :2], 0.0)

    def between(self, earlier: int, later: int) -> np.ndarray:
        return self.shift[earlier + 1:later + 1].sum(axis=0)

    def travel(self, first: int, last: int) -> float:
        """How far the camera wandered, in frame widths, summed."""
        return float(np.abs(self.shift[first:last]).sum())


@dataclass
class Track:
    frames: list[int] = field(default_factory=list)
    detections: list[int] = field(default_factory=list)
    boxes: list[np.ndarray] = field(default_factory=list)
    steps: list[float] = field(default_factory=list)

    def add(self, frame: int, detection: int, box: np.ndarray, step: float = 0.0):
        self.frames.append(frame)
        self.detections.append(detection)
        self.boxes.append(box)
        self.steps.append(step)

    @property
    def first(self) -> int:
        return self.frames[0]

    @property
    def last(self) -> int:
        return self.frames[-1]

    def covers(self, frame: int) -> bool:
        return self.first <= frame <= self.last

    def within(self, first: int, last: int) -> np.ndarray:
        frames = np.array(self.frames)
        return (frames >= first) & (frames < last)

    def sizes(self) -> np.ndarray:
        boxes = np.array(self.boxes)
        return np.sqrt((boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1]))


class Tracker:
    """Nearest-box matching, frame to frame, after undoing the camera. A bird
    may go unseen for a second and keep its track; a cut ends every track."""

    BIRDS = ("bird", "kite", "crow", "hawk", "owl", "eagle")
    MAX_GAP = 5
    REACH = 2.0
    DUPLICATE_IOU = 0.6

    def __init__(self, min_score: float = 0.4, min_length: int = 3):
        self.min_score = min_score
        self.min_length = min_length

    def tracks(self, index: ClipIndex) -> list[Track]:
        camera = Camera(index)
        keep = index.labelled(self.BIRDS) & (index.det_score >= self.min_score)
        by_frame = {}
        for detection in np.flatnonzero(keep):
            by_frame.setdefault(int(index.det_frame[detection]), []).append(detection)
        live, finished, previous = [], [], 0
        for frame in sorted(by_frame):
            if index.cuts[previous + 1:frame + 1].any():
                finished, live = finished + live, []
            previous = frame
            stale = [track for track in live if frame - track.last > self.MAX_GAP]
            finished += stale
            live = [track for track in live if frame - track.last <= self.MAX_GAP]
            detections = self._distinct(index, by_frame[frame])
            taken = self._match(index, camera, live, detections, frame)
            for detection in detections:
                if detection not in taken:
                    live.append(Track())
                    live[-1].add(frame, detection, index.det_box[detection])
        return [track for track in finished + live if len(track.frames) >= self.min_length]

    def _match(self, index, camera, live, detections, frame) -> set[int]:
        if not live or not detections:
            return set()
        cost = np.full((len(live), len(detections)), 1e6)
        for row, track in enumerate(live):
            expected = self._centre(track.boxes[-1]) + camera.between(track.last, frame)
            size = max(float(track.sizes()[-1]), 0.02)
            for column, detection in enumerate(detections):
                reach = np.linalg.norm(self._centre(index.det_box[detection]) - expected) / size
                if reach <= self.REACH * (frame - track.last):
                    cost[row, column] = reach
        taken = set()
        for row, column in zip(*linear_sum_assignment(cost)):
            if cost[row, column] < 1e6:
                live[row].add(frame, detections[column], index.det_box[detections[column]], float(cost[row, column]))
                taken.add(detections[column])
        return taken

    def _distinct(self, index, detections: list[int]) -> list[int]:
        kept = []
        for detection in sorted(detections, key=lambda d: -index.det_score[d]):
            if all(self._iou(index.det_box[detection], index.det_box[other]) < self.DUPLICATE_IOU for other in kept):
                kept.append(detection)
        return kept

    @staticmethod
    def _centre(box) -> np.ndarray:
        return np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])

    @staticmethod
    def _iou(a, b) -> float:
        width = min(a[2], b[2]) - max(a[0], b[0])
        height = min(a[3], b[3]) - max(a[1], b[1])
        if width <= 0 or height <= 0:
            return 0.0
        both = width * height
        return both / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - both)


class BirdsInView:
    """How many birds are in shot, frame by frame, from the tracks."""

    def __init__(self, index: ClipIndex, tracks: list[Track]):
        self.index = index
        self.tracks = tracks
        self.per_frame = np.zeros(index.frames, dtype=np.int32)
        for track in tracks:
            self.per_frame[track.first:track.last + 1] += 1

    def count(self, start_s: float, end_s: float, quantile: float) -> float:
        first, last = self.index.span(start_s, end_s)
        if last <= first:
            return 0.0
        return float(np.quantile(self.per_frame[first:last], quantile))
