"""Do birds stand taller after the moment? The height over the width of each
bird's own box in the 0129 tracks, after against before.

    crowgpt/.venv/bin/python experiments/0320-do-listeners-react/posture.py [quiet] [call]
"""

from __future__ import annotations

import sys

import numpy as np

from events import Scene
from paths import load, save

BEFORE = (-1.6, -0.2)
AFTER = (0.2, 1.8)
LEAST = 3


class Posture:
    def __init__(self, scene: Scene):
        self.scene = scene

    def change(self, moment: dict) -> list[float | None]:
        """One value a bird, in the moment's own order; nothing when its track was lost."""
        return [self._of(box, moment["at"]) for box in moment["birds"]]

    def _of(self, box: list[float], at: float) -> float | None:
        frame = int(round(at * self.scene.index.fps))
        for track in self.scene.tracks:
            near = int(np.argmin(np.abs(np.array(track.frames) - frame)))
            if np.allclose(track.boxes[near], box, atol=2e-4):
                return self._change(track, at)
        return None

    def _change(self, track, at: float) -> float | None:
        seconds = np.array(track.frames) / self.scene.index.fps - at
        boxes = np.array(track.boxes)
        tall = np.log((boxes[:, 3] - boxes[:, 1]) / (boxes[:, 2] - boxes[:, 0]))
        spans = [(seconds >= start) & (seconds <= end) for start, end in (BEFORE, AFTER)]
        if min(span.sum() for span in spans) < LEAST:
            return None
        before, after = (float(tall[span].mean()) for span in spans)
        return round(after - before, 4)


def main():
    kinds = sys.argv[1:] or ["quiet", "call"]
    by_clip = {}
    for moment in load("moments.json"):
        if moment["kind"] in kinds:
            by_clip.setdefault(moment["clip"], []).append(moment)
    found = {}
    for key, moments in by_clip.items():
        posture = Posture(Scene(key))
        found.update({moment["id"]: posture.change(moment) for moment in moments})
    save(f"posture-{'-'.join(kinds)}.json", found)
    values = [value for row in found.values() for value in row]
    print(len(found), "moments;", sum(value is not None for value in values), "of", len(values), "birds kept their track")


if __name__ == "__main__":
    main()
