"""What would a listener have to do to be seen? A known movement is painted into
real quiet footage and measured with the experiment's own `motion.py`.

    data/experiments/0320-do-listeners-react/venv/bin/python \
        experiments/0320-do-listeners-react/audit/planted.py
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cached import CLIPS, FIRST, USUAL, Cache, movement
from motion import PinnedBackground, Region, Studio, frame_size

cv2.setNumThreads(1)
CALL_FRAME, FRAME_S = 50, 0.04


@dataclass(frozen=True)
class Act:
    """A soft disc of the picture slides sideways by a share of the bird's size."""

    slide: float
    radius: float
    starts: tuple[float, ...]
    whole_bird: bool = False
    takes_s: float = 0.2

    def at(self, frame: int) -> float:
        steps = [np.clip(((frame - CALL_FRAME) * FRAME_S - start) / self.takes_s, 0, 1) for start in self.starts]
        return float(sum(step * (-1) ** i for i, step in enumerate(steps))) * self.slide


ACTS = {
    "one head turn": Act(0.2, 0.14, (0.3,)),
    "a head turn and back": Act(0.2, 0.14, (0.2, 0.6)),
    "the whole bird shifts a sixth of its size": Act(0.16, 0.45, (0.3,), whole_bird=True),
}


class Planted:
    def __init__(self, moment: dict, clip: dict):
        self.studio = Studio(moment, clip, frame_size(clip["key"]))
        self.film = self.studio.film
        self.background = PinnedBackground(self.film, moment["birds"] + moment["others"])
        self.box = moment["birds"][0]
        sides = np.array([self.film.width, self.film.height] * 2)
        self.left, self.top, self.right, self.bottom = np.array(self.box) * sides
        self.size = float(np.sqrt((self.right - self.left) * (self.bottom - self.top)))

    def responses(self) -> dict[str, float]:
        gain, real = self.studio._gain(self.background), self.film.frames
        found = {"nothing": self._response(gain)}
        for name, act in ACTS.items():
            self.film.frames = np.array([self.paint(frame, act, number) for number, frame in enumerate(real)])
            found[name] = self._response(gain)
            self.film.frames = real
        return found

    def _response(self, gain) -> float:
        change = Region(self.film, self.background, self.studio._grown(self.box)).change(gain)
        change = np.nan_to_num(change, nan=-1).tolist()
        return float(np.log(movement(change, FIRST) / movement(change, USUAL)))

    def head(self) -> tuple[float, float]:
        """The middle of the dark pixels just under the bird's highest dark point."""
        top, left = int(max(0, self.top)), int(max(0, self.left))
        bird = self.film.frames[CALL_FRAME][top:int(self.bottom), left:int(self.right)]
        dark = bird < np.quantile(bird, 0.35)
        rows = np.flatnonzero(dark.mean(axis=1) > 0.08)
        first = rows[0] if len(rows) else 0
        deep = max(2, int(0.14 * len(bird)))
        columns = np.nonzero(dark[first:first + deep])[1]
        middle = columns.mean() if len(columns) else bird.shape[1] / 2
        return left + middle, top + first + deep / 2

    def paint(self, frame: np.ndarray, act: Act, number: int) -> np.ndarray:
        slide = act.at(number) * self.size
        if not slide:
            return frame
        x, y = ((self.left + self.right) / 2, (self.top + self.bottom) / 2) if act.whole_bird else self.head()
        x, y = (np.linalg.inv(self.background.to_middle[number]) @ [x, y, 1])[:2]
        radius = act.radius * self.size
        top, bottom = (int(np.clip(y + side * 3 * radius, 0, frame.shape[0])) for side in (-1, 1))
        left, right = (int(np.clip(x + side * 3 * radius, 0, frame.shape[1])) for side in (-1, 1))
        if bottom - top < 4 or right - left < 4:
            return frame
        down, across = np.mgrid[top:bottom, left:right].astype(np.float32)
        soft = np.exp(-((across - x) ** 2 + (down - y) ** 2) / (2 * radius ** 2))
        painted = frame.copy()
        painted[top:bottom, left:right] = cv2.remap(frame, (across - slide * soft).astype(np.float32), down,
                                                    cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return painted


def respond(job) -> dict[str, float] | None:
    planted = Planted(*job)
    return planted.responses() if planted.film.complete and planted.background.held else None


def quiet_jobs() -> list:
    cache, clips = Cache(), {row["key"]: row for row in json.loads(CLIPS.read_text())}
    people = defaultdict(list)
    for moment in cache.read():
        if moment.kind == "quiet" and moment.company:
            people[moment.person].append(moment.id)
    random = np.random.default_rng(5)
    chosen = [names[random.integers(len(names))] for names in people.values()]
    return [(cache.moments[name], clips[cache.moments[name]["clip"]]) for name in chosen]


def main():
    with ProcessPoolExecutor(3) as pool:
        rows = [row for row in pool.map(respond, quiet_jobs()) if row]
    table = {}
    for name in ACTS:
        rise = np.array([row[name] - row["nothing"] for row in rows])
        table[name] = {"people": len(rows), "mean_rise": round(float(rise.mean()), 3),
                       "median_rise": round(float(np.median(rise)), 3),
                       "tenth_to_ninetieth": np.quantile(rise, [0.1, 0.9]).round(3).tolist()}
        print(name, table[name])
    (Path(__file__).parent / "planted.json").write_text(json.dumps(table, indent=1) + "\n")


if __name__ == "__main__":
    main()
