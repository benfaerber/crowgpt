"""Measures how much each bird moves around a moment, at 25 frames a second,
after the background has been pinned in place.

Every region is fixed at the place the bird held at the moment itself, so
nothing depends on a tracker keeping hold of a bird that reacts.

    data/experiments/0320-do-listeners-react/venv/bin/python \
        experiments/0320-do-listeners-react/motion.py [quiet] [call]
"""

from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass

import cv2
import numpy as np

from paths import OUT_DIR, WORKERS, load, manifest

cv2.setNumThreads(1)


@dataclass(frozen=True)
class Shot:
    fps: int = 25
    before_s: float = 2.0
    after_s: float = 3.0
    long_side: int = 960
    lag: int = 3

    @property
    def frames(self) -> int:
        return int(round((self.before_s + self.after_s) * self.fps))

    @property
    def middle(self) -> int:
        return int(round(self.before_s * self.fps))


SHOT = Shot()


class Film:
    """The grey frames around a moment."""

    def __init__(self, video: str, at: float, size: tuple[int, int], shot: Shot = SHOT):
        scale = shot.long_side / max(size)
        self.width, self.height = (2 * int(round(side * scale / 2)) for side in size)
        command = ["ffmpeg", "-v", "error", "-threads", "1", "-ss", f"{at - shot.before_s:.3f}", "-i", video, "-an",
                   "-vf", f"fps={shot.fps},scale={self.width}:{self.height}:flags=area,format=gray",
                   "-frames:v", str(shot.frames), "-f", "rawvideo", "-"]
        raw = subprocess.run(command, capture_output=True, check=False).stdout
        count = len(raw) // (self.width * self.height)
        self.frames = np.frombuffer(raw[:count * self.width * self.height], np.uint8).reshape(
            count, self.height, self.width)

    @property
    def complete(self) -> bool:
        return len(self.frames) >= SHOT.frames - 1


class PinnedBackground:
    """The transform taking every frame onto the middle one, from background
    points only; birds and their surroundings are masked out."""

    MIN_POINTS = 12

    def __init__(self, film: Film, boxes: list[list[float]]):
        self.film = film
        self.mask = np.full((film.height, film.width), 255, np.uint8)
        for box in boxes:
            left, top, right, bottom = self.pixels(box, film, 0.3)
            self.mask[top:bottom, left:right] = 0
        self.to_middle = [None] * len(film.frames)
        self.points = np.zeros(len(film.frames), int)
        self._follow()

    @staticmethod
    def pixels(box, film: Film, margin: float) -> tuple[int, int, int, int]:
        width, height = box[2] - box[0], box[3] - box[1]
        left, right = (box[0] - margin * width) * film.width, (box[2] + margin * width) * film.width
        top, bottom = (box[1] - margin * height) * film.height, (box[3] + margin * height) * film.height
        return (max(0, int(left)), max(0, int(top)), min(film.width, int(np.ceil(right))),
                min(film.height, int(np.ceil(bottom))))

    def _follow(self):
        middle = min(SHOT.middle, len(self.film.frames) - 1)
        self.to_middle[middle] = np.eye(3)
        self.points[middle] = np.iinfo(int).max
        for step, stop in ((1, len(self.film.frames)), (-1, -1)):
            for frame in range(middle + step, stop, step):
                self.to_middle[frame] = self._onto_middle(frame, frame - step)

    def _onto_middle(self, frame: int, neighbour: int) -> np.ndarray | None:
        onward = self.to_middle[neighbour]
        if onward is None:
            return None
        mask = cv2.warpPerspective(self.mask, np.linalg.inv(onward), (self.film.width, self.film.height), borderValue=0)
        found = cv2.goodFeaturesToTrack(self.film.frames[neighbour], 300, 0.01, 12, mask=mask)
        if found is None or len(found) < self.MIN_POINTS:
            return None
        moved, tracked, _ = cv2.calcOpticalFlowPyrLK(self.film.frames[neighbour], self.film.frames[frame], found, None,
                                                     winSize=(21, 21), maxLevel=3)
        good = tracked.ravel() == 1
        if good.sum() < self.MIN_POINTS:
            return None
        back, inliers = cv2.estimateAffinePartial2D(moved[good], found[good], method=cv2.RANSAC,
                                                    ransacReprojThreshold=1.0)
        if back is None or inliers.sum() < self.MIN_POINTS:
            return None
        self.points[frame] = int(inliers.sum())
        return onward @ np.vstack([back, [0, 0, 1]])

    @property
    def held(self) -> bool:
        return all(transform is not None for transform in self.to_middle)

    def travel(self) -> np.ndarray:
        """How far the middle of the picture moved at each frame, in frame widths."""
        centre = np.array([self.film.width / 2, self.film.height / 2, 1.0])
        places = np.array([(transform @ centre)[:2] for transform in self.to_middle])
        return np.linalg.norm(np.diff(places, axis=0, prepend=places[:1]), axis=1) / self.film.width


class Region:
    """One fixed rectangle of the pinned picture and how much it changes."""

    SIDE = 64

    def __init__(self, film: Film, background: PinnedBackground, box):
        left, top, right, bottom = (value * side for value, side in
                                    zip(box, (film.width, film.height, film.width, film.height)))
        scale = min(1.0, self.SIDE / max(right - left, bottom - top))
        size = max(8, int(round((right - left) * scale))), max(8, int(round((bottom - top) * scale)))
        place = np.array([[size[0] / (right - left), 0, -left * size[0] / (right - left)],
                          [0, size[1] / (bottom - top), -top * size[1] / (bottom - top)], [0, 0, 1]])
        self.patches, self.shown = [], []
        everywhere = np.ones((film.height, film.width), np.uint8)
        for frame, transform in zip(film.frames, background.to_middle):
            self.patches.append(cv2.warpPerspective(frame, place @ transform, size, flags=cv2.INTER_AREA).astype(np.float32))
            self.shown.append(cv2.warpPerspective(everywhere, place @ transform, size, flags=cv2.INTER_NEAREST).mean())
        self.patches = np.array(self.patches)

    def change(self, gain: np.ndarray) -> np.ndarray:
        """Mean grey-level change from three frames earlier to each frame."""
        lit = self.patches * gain[:, None, None]
        change = np.full(len(lit), np.nan)
        change[SHOT.lag:] = np.abs(lit[SHOT.lag:] - lit[:-SHOT.lag]).mean(axis=(1, 2))
        return change

    def texture(self) -> float:
        middle = self.patches[min(SHOT.middle, len(self.patches) - 1)]
        return float(np.mean(np.hypot(*np.gradient(middle))))


class Studio:
    """Everything measured at one moment."""

    GROW = 0.125
    PHANTOM_TRIES = 60

    def __init__(self, moment: dict, clip: dict, size: tuple[int, int]):
        self.moment = moment
        self.film = Film(clip["video"], moment["at"], size)
        self.random = np.random.default_rng(int(moment["id"], 16))

    def measure(self) -> dict:
        if not self.film.complete:
            return {"status": "film too short"}
        boxes = self.moment["birds"]
        background = PinnedBackground(self.film, boxes + self.moment["others"])
        if not background.held:
            return {"status": "background not held"}
        gain = self._gain(background)
        birds = [Region(self.film, background, self._grown(box)) for box in boxes]
        phantoms = [self._phantom(background, box, bird) for box, bird in zip(boxes, birds)]
        return {
            "status": "measured",
            "birds": [self._reading(bird, box, gain) for bird, box in zip(birds, boxes)],
            "phantoms": [self._reading(phantom, box, gain) if phantom else None for phantom, box in zip(phantoms, boxes)],
            "camera": np.round(background.travel(), 6).tolist(),
            "gain": np.round(gain, 4).tolist(),
            "points": int(background.points.min()),
        }

    def _gain(self, background: PinnedBackground) -> np.ndarray:
        light = np.array([frame[::4, ::4].mean() for frame in self.film.frames])
        return light[min(SHOT.middle, len(light) - 1)] / np.maximum(light, 1.0)

    def _grown(self, box):
        width, height = box[2] - box[0], box[3] - box[1]
        return [box[0] - self.GROW * width, box[1] - self.GROW * height,
                box[2] + self.GROW * width, box[3] + self.GROW * height]

    def _phantom(self, background, box, bird: Region) -> Region | None:
        """A bird-sized piece of background as textured as the bird allows."""
        grown = self._grown(box)
        width, height = grown[2] - grown[0], grown[3] - grown[1]
        taken = [self._grown(other) for other in self.moment["birds"] + self.moment["others"]]
        best, gap = None, np.inf
        middle = self.film.frames[SHOT.middle]
        slope = cv2.magnitude(cv2.Sobel(middle, cv2.CV_32F, 1, 0), cv2.Sobel(middle, cv2.CV_32F, 0, 1))
        wanted = self._mean_in(slope, grown)
        for _ in range(self.PHANTOM_TRIES):
            if width >= 1 or height >= 1:
                return None
            left, top = self.random.uniform(0, 1 - width), self.random.uniform(0, 1 - height)
            place = [left, top, left + width, top + height]
            if any(min(place[2], t[2]) > max(place[0], t[0]) and min(place[3], t[3]) > max(place[1], t[1]) for t in taken):
                continue
            away = abs(self._mean_in(slope, place) - wanted)
            if away < gap:
                best, gap = place, away
        return Region(self.film, background, best) if best else None

    def _mean_in(self, picture, box) -> float:
        left, top, right, bottom = PinnedBackground.pixels(box, self.film, 0.0)
        return float(picture[top:bottom, left:right].mean()) if right > left and bottom > top else 0.0

    @staticmethod
    def _reading(region: Region, box, gain) -> dict:
        return {"change": np.round(np.nan_to_num(region.change(gain), nan=-1), 3).tolist(),
                "shown": round(float(np.quantile(region.shown, 0.02)), 3), "texture": round(region.texture(), 3),
                "size": round(float(np.sqrt((box[2] - box[0]) * (box[3] - box[1]))), 4)}


def frame_size(key: str) -> tuple[int, int]:
    from tracks import ClipIndex

    meta = ClipIndex.of(key).meta
    return meta["width"], meta["height"]


def film(job: tuple[dict, list[dict]]) -> list[dict]:
    clip, moments = job
    size, found = frame_size(clip["key"]), []
    for moment in moments:
        try:
            found.append({"id": moment["id"], **Studio(moment, clip, size).measure()})
        except (cv2.error, ValueError) as error:
            found.append({"id": moment["id"], "status": f"failed: {type(error).__name__}"})
    return found


def main():
    from crowgpt.progress import Run

    clips, waiting = manifest(), {}
    kept = OUT_DIR / "motion.jsonl"
    done = {json.loads(line)["id"] for line in kept.open()} if kept.exists() else set()
    wanted = sys.argv[1:] or ["quiet", "call"]
    for moment in load("moments.json"):
        if moment["id"] not in done and moment["kind"] in wanted:
            waiting.setdefault(moment["clip"], []).append(moment)
    total, count = sum(map(len, waiting.values())), 0
    run = Run("0320 listeners: measuring movement", ["movement"])
    with run.stage("movement") as stage, ProcessPoolExecutor(WORKERS) as pool, kept.open("a") as sink:
        jobs = [pool.submit(film, (clips[key], moments)) for key, moments in waiting.items()]
        for future in as_completed(jobs):
            for row in future.result():
                sink.write(json.dumps(row) + "\n")
                count += 1
            sink.flush()
            stage.update(count, total=total, extra="moments measured")


if __name__ == "__main__":
    main()
