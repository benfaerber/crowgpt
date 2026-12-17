"""Where 0129's index sees a second bird come to rest beside one already in
view, and where it sees a bird in view with nobody arriving.

Positions are read in a frame that moves with the camera, so clips need only
hold steady for the seconds around a moment. Nothing here opens the audio.

    data/venvs/video-index/bin/python experiments/0323-someone-arrives/moments.py
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field
from functools import cached_property
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0323-someone-arrives"
INDEX_DIR = DATA_DIR / "experiments" / "0129-dense-video-index"
WORKERS = 3

sys.path.insert(0, str(REPO / "experiments" / "0129-dense-video-index"))
sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402
from prompts import WHICH_ANIMAL, PromptBank  # noqa: E402
from tracks import Camera, ClipIndex, Track, Tracker  # noqa: E402


@dataclass(frozen=True)
class Rules:
    reach_s: float = 3.0
    settle_s: float = 1.2
    looks: int = 4
    still_reach: float = 1.0
    flew: float = 1.5
    born_s: float = 0.4
    overlap: float = 0.2
    empty_share: float = 0.25
    resident_cover: float = 0.4
    resident_drift: float = 3.0
    zoom: float = 1.33
    travel_per_s: float = 0.2
    smallest: float = 0.025
    most_before: float = 4.0
    corvid: float = 0.15
    changed: float = 0.5
    seen: float = 0.3
    counted: float = 0.5
    edge_s: float = 6.2
    last_s: float = 290.0
    quiet_s: float = 6.0
    pretend_gap_s: float = 8.0
    most_pretend: int = 6


@dataclass
class Moment:
    kind: str
    t: float
    entry: str = ""
    before: float = 0.0
    after: float = 0.0
    size: float = 0.0
    corvid: float = 0.0
    newcomer: list = field(default_factory=list)
    resident: list = field(default_factory=list)


class Scene:
    """One clip's boxes in coordinates that move with the camera."""

    def __init__(self, key: str, index: ClipIndex, bank: PromptBank, rules: Rules):
        self.key, self.index, self.bank, self.rules = key, index, bank, rules
        self.fps = index.fps
        self.camera = Camera(index)
        self.drift = np.cumsum(self.camera.shift, axis=0)
        self.tracks = Tracker(0.5, rules.looks).tracks(index)

    def still_box(self, box: np.ndarray, frame: int) -> np.ndarray:
        return box - np.tile(self.drift[frame], 2)

    @cached_property
    def by_frame(self) -> dict[int, np.ndarray]:
        keep = np.flatnonzero(self.index.labelled(Tracker.BIRDS) & (self.index.det_score >= self.rules.seen))
        frames = {}
        for detection in keep:
            frame = int(self.index.det_frame[detection])
            frames.setdefault(frame, []).append(self.still_box(self.index.det_box[detection], frame))
        return {frame: np.array(boxes) for frame, boxes in frames.items()}

    @cached_property
    def counts(self) -> np.ndarray:
        keep = self.index.labelled(Tracker.BIRDS) & (self.index.det_score >= self.rules.counted)
        return np.bincount(self.index.det_frame[keep], minlength=self.index.frames)

    @cached_property
    def corvid_share(self) -> dict[int, float]:
        if not len(self.index.crop_det):
            return {}
        share = self.bank.answer(WHICH_ANIMAL, self.index.crop_taxonomic)[:, 0]
        return dict(zip(self.index.crop_det.tolist(), share.tolist()))

    def corvid(self, track: Track) -> float:
        read = [self.corvid_share[d] for d in track.detections if d in self.corvid_share]
        return float(np.median(read)) if read else 0.0

    def number(self, start: int, stop: int) -> float:
        return float(np.median(self.counts[max(start, 0):stop])) if stop > max(start, 0) else 0.0

    def occupied(self, place: np.ndarray, start: int, stop: int) -> float:
        hits = [frame in self.by_frame and self._overlaps(place, self.by_frame[frame]).any()
                for frame in range(max(start, 0), stop)]
        return float(np.mean(hits)) if hits else 1.0

    def _overlaps(self, box, others) -> np.ndarray:
        width = np.clip(np.minimum(box[2], others[:, 2]) - np.maximum(box[0], others[:, 0]), 0, None)
        height = np.clip(np.minimum(box[3], others[:, 3]) - np.maximum(box[1], others[:, 1]), 0, None)
        area = lambda b: (b[..., 2] - b[..., 0]) * (b[..., 3] - b[..., 1])  # noqa: E731
        return width * height / np.maximum(area(box) + area(others) - width * height, 1e-9) >= self.rules.overlap

    def steady(self, start: int, stop: int) -> bool:
        if start < 0 or stop > self.index.frames or self.index.cuts[start:stop].any():
            return False
        return self.camera.travel(start, stop) <= self.rules.travel_per_s * (stop - start) / self.fps

    def trail(self, track: Track, t: float) -> list:
        return [[round(frame / self.fps, 2), *(round(float(edge), 4) for edge in box)]
                for frame, box in zip(track.frames, track.boxes) if abs(frame / self.fps - t) <= self.rules.reach_s + 1]


class Path2D:
    """A track laid out in camera-free coordinates."""

    def __init__(self, scene: Scene, track: Track):
        self.track = track
        self.frames = np.array(track.frames)
        self.boxes = np.array([scene.still_box(box, frame) for frame, box in zip(track.frames, track.boxes)])
        self.centres = np.c_[self.boxes[:, [0, 2]].mean(axis=1), self.boxes[:, [1, 3]].mean(axis=1)]
        self.sizes = track.sizes()

    def between(self, start: int, stop: int) -> np.ndarray:
        return (self.frames >= start) & (self.frames < stop)


class PlaceThenAndNow:
    """Whether the spot a bird came to rest on looked the same two seconds
    earlier, which means the detector had only just noticed a bird that was
    there all along."""

    BEFORE_S, AFTER_S = 2.0, 1.0
    SLIDE = 3

    def __init__(self):
        self.videos = {clip["key"]: clip["video"] for clip in json.loads((INDEX_DIR / "manifest.json").read_text())}

    def likeness(self, scene: Scene, place: np.ndarray, frame: int) -> float:
        patches = []
        for offset in (-self.BEFORE_S, self.AFTER_S):
            at = min(max(frame + int(offset * scene.fps), 0), scene.index.frames - 1)
            picture = self._picture(scene, at / scene.fps)
            if picture is None:
                return 0.0
            patches.append((picture, place + np.tile(scene.drift[at], 2)))
        (early, there), (late, here) = patches
        now = self._patch(late, here, 0, 0)
        steps = range(-self.SLIDE, self.SLIDE + 1)
        return max((self._alike(self._patch(early, there, x, y), now) for x in steps for y in steps), default=0.0)

    def _picture(self, scene: Scene, t: float) -> np.ndarray | None:
        width = 480
        height = int(round(width / scene.index.aspect / 2)) * 2
        raw = subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-ss", f"{t:.2f}", "-i", self.videos[scene.key],
                              "-frames:v", "1", "-vf", f"scale={width}:{height}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                             capture_output=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(height, width).astype(float) if len(raw) == width * height else None

    @staticmethod
    def _patch(picture: np.ndarray, box: np.ndarray, x: int, y: int) -> np.ndarray:
        height, width = picture.shape
        left, right = int(box[0] * width) + x, int(box[2] * width) + x + 1
        top, bottom = int(box[1] * height) + y, int(box[3] * height) + y + 1
        rows, columns = np.arange(top, bottom).clip(0, height - 1), np.arange(left, right).clip(0, width - 1)
        return picture[np.ix_(rows, columns)]

    @staticmethod
    def _alike(a: np.ndarray, b: np.ndarray) -> float:
        rows, columns = min(a.shape[0], b.shape[0]), min(a.shape[1], b.shape[1])
        a, b = a[:rows, :columns] - a.mean(), b[:rows, :columns] - b.mean()
        return float((a * b).sum() / max(np.sqrt((a ** 2).sum() * (b ** 2).sum()), 1e-6))


class MomentFinder:
    def __init__(self, rules: Rules = Rules()):
        self.rules = rules
        self.bank = PromptBank()
        self.places = PlaceThenAndNow()

    def clip(self, row: dict) -> dict:
        index = ClipIndex.of(row["key"])
        found = {"key": row["key"], "uploader": row["uploader"], "seconds": row["seconds"], "moments": []}
        if index is None or not index.readable or row["seconds"] < 2 * self.rules.edge_s:
            return found
        scene = Scene(row["key"], index, self.bank, self.rules)
        paths = [Path2D(scene, track) for track in scene.tracks]
        arrivals = self._distinct([m for path in paths if (m := self._arrival(scene, paths, path))])
        pretend = self._pretend(scene, paths, [m.t for m in arrivals], row["key"])
        found["moments"] = [asdict(m) for m in arrivals + pretend]
        return found

    def _span(self, scene: Scene, frame: int) -> tuple[int, int]:
        reach = int(self.rules.reach_s * scene.fps)
        return frame - reach, frame + reach + 1

    def _in_reach(self, scene: Scene, frame: int) -> bool:
        t = frame / scene.fps
        return self.rules.edge_s <= t <= min(scene.index.frames / scene.fps, self.rules.last_s + 10) - self.rules.edge_s

    def _arrival(self, scene: Scene, paths: list[Path2D], path: Path2D) -> Moment | None:
        rules, fps = self.rules, scene.fps
        settled = self._settles(path, fps)
        if settled is None or not self._in_reach(scene, settled):
            return None
        start, stop = self._span(scene, settled)
        if not scene.steady(start, stop):
            return None
        after = path.between(settled, settled + int(rules.settle_s * fps) + 1)
        place = np.median(path.boxes[after], axis=0)
        size = float(np.median(path.sizes[after]))
        came = path.between(start, settled)
        if came.any():
            far = np.linalg.norm(path.centres[came] - path.centres[after].mean(axis=0), axis=1).max() / size
            entry = "flew" if far >= rules.flew else "born"
            first_seen = int(path.frames[came][0])
        else:
            entry, first_seen = "born", settled
        if entry == "born" and settled - path.frames[0] > rules.born_s * fps:
            return None
        if path.frames[0] < start or size < rules.smallest:
            return None
        if scene.occupied(place, start, max(first_seen - 1, start + 1)) > rules.empty_share:
            return None
        before_n = scene.number(start, first_seen - 1)
        after_n = scene.number(settled + 2, stop)
        resident = self._resident(scene, paths, settled, path, corvid=0.0)
        if resident is None or not 1 <= before_n <= rules.most_before or after_n < before_n + 1:
            return None
        if self.places.likeness(scene, place, settled) > rules.changed:
            return None
        t = settled / fps
        return Moment("arrival", round(t, 1), entry, before_n, after_n, round(size, 3),
                      round(scene.corvid(path.track), 2), scene.trail(path.track, t), scene.trail(resident.track, t))

    def _settles(self, path: Path2D, fps: int) -> int | None:
        """The first frame from which the bird stays where it is."""
        for at, frame in enumerate(path.frames):
            window = path.between(frame, frame + int(self.rules.settle_s * fps) + 1)
            if window.sum() < self.rules.looks:
                continue
            middle = np.median(path.centres[window], axis=0)
            if np.linalg.norm(path.centres[window] - middle, axis=1).max() <= self.rules.still_reach * path.sizes[at]:
                return int(frame)
        return None

    def _resident(self, scene: Scene, paths, frame: int, newcomer: Path2D | None, corvid: float = Rules.corvid) -> Path2D | None:
        rules = self.rules
        start, stop = self._span(scene, frame)
        half = int(0.5 * scene.fps)
        fits = []
        for path in paths:
            if path is newcomer:
                continue
            before, after = path.between(start, frame - half), path.between(frame + half, stop)
            if min(before.sum(), after.sum()) < rules.resident_cover * (frame - half - start):
                continue
            grown = float(np.median(path.sizes[after]) / np.median(path.sizes[before]))
            size = float(np.median(path.sizes[before]))
            moved = float(np.linalg.norm(np.median(path.centres[after], axis=0) - np.median(path.centres[before], axis=0)))
            if (1 / rules.zoom <= grown <= rules.zoom and moved <= rules.resident_drift * size
                    and size >= rules.smallest and scene.corvid(path.track) >= corvid):
                fits.append((size, path))
        return max(fits, key=lambda fit: fit[0])[1] if fits else None

    def _distinct(self, moments: list[Moment]) -> list[Moment]:
        kept = []
        for moment in sorted(moments, key=lambda m: m.t):
            if not kept or moment.t - kept[-1].t > self.rules.reach_s:
                kept.append(moment)
        return kept

    def _pretend(self, scene: Scene, paths, arrivals: list[float], key: str) -> list[Moment]:
        """Moments with a bird in view and the number in view unchanged for
        six seconds either side, spread through the clip."""
        rules, fps = self.rules, scene.fps
        quiet = int(rules.quiet_s * fps)
        usable = []
        for frame in range(int(rules.edge_s * fps), scene.index.frames - int(rules.edge_s * fps)):
            t = frame / fps
            if not self._in_reach(scene, frame) or any(abs(t - a) < 12 for a in arrivals):
                continue
            before, after = scene.number(frame - quiet, frame), scene.number(frame, frame + quiet)
            most = np.quantile(scene.counts[frame - quiet:frame + quiet], 0.9)
            if 1 <= before <= rules.most_before and after == before and most <= before:
                usable.append(frame)
        draw = random.Random(f"0323:{key}")
        draw.shuffle(usable)
        kept = []
        for frame in usable:
            if len(kept) >= rules.most_pretend:
                break
            if any(abs(frame - other) < rules.pretend_gap_s * fps for other in kept):
                continue
            if scene.steady(*self._span(scene, frame)) and self._resident(scene, paths, frame, None):
                kept.append(frame)
        moments = []
        for frame in sorted(kept):
            resident = self._resident(scene, paths, frame, None)
            t = frame / fps
            moments.append(Moment("pretend", round(t, 1), "", scene.number(frame - quiet, frame),
                                  scene.number(frame, frame + quiet), 0.0, 0.0, [], scene.trail(resident.track, t)))
        return moments


_finder = None


def _find(row: dict) -> dict:
    global _finder
    _finder = _finder or MomentFinder()
    return _finder.clip(row)


def main():
    survey = [row for row in json.loads((INDEX_DIR / "survey.json").read_text()) if row["birds_seen"]]
    run = Run("0323 — arrivals in the video index", stages=["find"])
    found = []
    with run.stage("find") as stage, ProcessPoolExecutor(WORKERS) as pool:
        stage.update(0, total=len(survey))
        for clip in pool.map(_find, survey, chunksize=8):
            found.append(clip)
            if len(found) % 100 == 0 or len(found) == len(survey):
                stage.update(len(found), total=len(survey))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "moments.json").write_text(json.dumps(found) + "\n")
    for kind in ("arrival", "pretend"):
        clips = [clip for clip in found if any(m["kind"] == kind for m in clip["moments"])]
        entries = Counter(m["entry"] for clip in clips for m in clip["moments"] if m["kind"] == kind)
        print(kind, sum(entries.values()), dict(entries), len(clips), "clips", len({c["uploader"] for c in clips}), "uploaders")


if __name__ == "__main__":
    main()
