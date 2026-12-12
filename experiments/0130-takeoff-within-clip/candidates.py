"""The moments worth a contact sheet: every take-off and landing 0129's index
reads on a steady camera, with the path of the bird it was following, and one
quiet moment from each steady clip that has no such event.

    data/venvs/video-index/bin/python experiments/0130-takeoff-within-clip/candidates.py
"""

from __future__ import annotations

import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA_DIR = Path(os.environ.get("DATA_DIR", REPO / "data"))
OUT_DIR = DATA_DIR / "experiments" / "0130-takeoff-within-clip"
INDEX_DIR = DATA_DIR / "experiments" / "0129-dense-video-index"

sys.path.insert(0, str(REPO / "experiments" / "0129-dense-video-index"))
sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402
from readings import ClipReading  # noqa: E402
from survey import EDGE_S, Surveyor  # noqa: E402
from tracks import ClipIndex, Track  # noqa: E402

TRAIL_S = 4.0


@dataclass
class Moment:
    kind: str
    t: float
    trail: list[list[float]]


@dataclass
class CandidateClip:
    key: str
    uploader: str
    seconds: float
    most_birds: int
    events: list[Moment] = field(default_factory=list)
    decoy: Moment | None = None


class MomentFinder:
    """Re-reads one clip's index the way the survey did, keeping the track
    behind each event so a sheet can show which bird it was."""

    def __init__(self):
        self.surveyor = Surveyor()

    def clip(self, row: dict) -> CandidateClip:
        index = ClipIndex.of(row["key"])
        reading = ClipReading(index, self.surveyor.bank)
        found = CandidateClip(row["key"], row["uploader"], row["seconds"], row["most_birds"])
        flying = self.surveyor._flying(index)
        for track in reading.tracks:
            for t, up in self.surveyor._switches(index, track, flying):
                if EDGE_S <= t <= row["seconds"] - EDGE_S:
                    found.events.append(Moment("takeoff" if up else "landing", t, self._trail(index, track, t)))
        found.events.sort(key=lambda moment: moment.t)
        if not found.events and reading.tracks:
            found.decoy = self._decoy(index, reading.tracks, row)
        return found

    def _decoy(self, index: ClipIndex, tracks: list[Track], row: dict) -> Moment | None:
        longest = max(tracks, key=lambda track: len(track.frames))
        times = [frame / index.fps for frame in longest.frames]
        usable = [t for t in times if EDGE_S <= t <= row["seconds"] - EDGE_S and times[0] + 1 <= t <= times[-1] - 1]
        if not usable:
            return None
        t = random.Random(f"0130:{row['key']}").choice(usable)
        return Moment("decoy", round(t, 1), self._trail(index, longest, t))

    @staticmethod
    def _trail(index: ClipIndex, track: Track, t: float) -> list[list[float]]:
        first, last = (t - TRAIL_S) * index.fps, (t + TRAIL_S) * index.fps
        return [[frame / index.fps, *(round(float(edge), 4) for edge in box)]
                for frame, box in zip(track.frames, track.boxes) if first <= frame <= last]


class Candidates:
    PATH = OUT_DIR / "candidates.json"

    def __init__(self, clips: list[dict]):
        self.clips = clips

    @classmethod
    def load(cls) -> "Candidates":
        return cls(json.loads(cls.PATH.read_text()))

    @property
    def with_events(self) -> list[dict]:
        return [clip for clip in self.clips if clip["events"]]

    @property
    def controls(self) -> list[dict]:
        return [clip for clip in self.clips if not clip["events"]]


_finder = None


def _find(row: dict) -> dict:
    global _finder
    _finder = _finder or MomentFinder()
    return asdict(_finder.clip(row))


def main():
    survey = json.loads((INDEX_DIR / "survey.json").read_text())
    steady = [row for row in survey if row["steady"] and row["birds_seen"]]
    run = Run("0130 — take-off candidates from the video index", stages=["find"])
    found = []
    with run.stage("find") as stage, ProcessPoolExecutor(24) as pool:
        stage.update(0, total=len(steady))
        for clip in pool.map(_find, steady, chunksize=8):
            found.append(clip)
            if len(found) % 100 == 0 or len(found) == len(steady):
                stage.update(len(found), total=len(steady))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    Candidates.PATH.write_text(json.dumps(found) + "\n")
    candidates = Candidates(found)
    kinds = [moment["kind"] for clip in found for moment in clip["events"]]
    print(f"{len(found)} steady clips: {len(candidates.with_events)} with events "
          f"({kinds.count('takeoff')} take-offs, {kinds.count('landing')} landings), "
          f"{len(candidates.controls)} controls, {sum(1 for c in found if c['decoy'])} with a decoy")


if __name__ == "__main__":
    main()
