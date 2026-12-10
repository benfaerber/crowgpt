"""Exploratory: what the index holds across the whole corpus, counted as the
events the next experiments would be built on. Each count is a number of
candidates to look at, not a number of confirmed events.

The raptor and food thresholds were raised from 0.5 to 0.9 after looking at
every labelled clip, held-out ones included: at 0.5 the raptor reading fired
on 12-28% of ordinary crow clips and at 0.9 on about 2%, keeping 85% of the
fixed-camera raptors. Food at 0.9 is right about six times in ten. The
flying threshold was never checked against anything.

    data/venvs/video-index/bin/python experiments/0129-dense-video-index/survey.py
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field

import numpy as np

from corpus import HERE, OUT_DIR, REPO, Clip, Corpus
from prompts import FLYING, PromptBank
from readings import ClipReading
from tracks import ClipIndex, Track

sys.path.insert(0, str(REPO / "crowgpt" / "src"))
from crowgpt.progress import Run  # noqa: E402

EDGE_S = 3.0
FLYING_SHARE = 0.5
RAPTOR_SHARE = 0.9
FOOD_SHARE = 0.9
STEADY_PAN = 0.05
RUN = 2


@dataclass
class ClipSurvey:
    key: str
    uploader: str
    seconds: float
    birds_seen: bool = False
    most_birds: int = 0
    steady: bool = False
    takeoffs: list[float] = field(default_factory=list)
    landings: list[float] = field(default_factory=list)
    arrivals: list[float] = field(default_factory=list)
    raptor: float = 0.0
    raptor_enters: float | None = None
    food: float = 0.0


class Surveyor:
    def __init__(self):
        self.bank = PromptBank()

    def survey(self, clip: Clip) -> ClipSurvey:
        index = ClipIndex.of(clip.key)
        seconds = index.frames / index.fps
        row = ClipSurvey(clip.key, clip.uploader, round(seconds, 1))
        if not index.readable:
            return row
        reading = ClipReading(index, self.bank)
        row.birds_seen = bool(reading.tracks)
        row.most_birds = int(reading.in_view.per_frame.max(initial=0))
        row.steady = reading.pan(0, seconds) <= STEADY_PAN and not index.cuts.any()
        row.raptor = round(reading.raptor(0, seconds), 3)
        row.food = round(reading.food(0, seconds), 3)
        row.raptor_enters = self._raptor_enters(reading, seconds)
        flying = self._flying(index)
        for track in reading.tracks:
            switches = self._switches(index, track, flying)
            row.takeoffs += [t for t, up in switches if up and EDGE_S <= t <= seconds - EDGE_S]
            row.landings += [t for t, up in switches if not up and EDGE_S <= t <= seconds - EDGE_S]
            born = track.first / index.fps
            if EDGE_S <= born <= seconds - EDGE_S and not index.cuts[max(0, track.first - index.fps):track.first + 1].any():
                row.arrivals.append(round(born, 1))
        return row

    def _flying(self, index: ClipIndex) -> dict[int, bool]:
        """Detection number to whether its crop reads as a bird in flight."""
        if not len(index.crop_det):
            return {}
        share = self.bank.answer(FLYING, index.crop_general)[:, 0]
        return {int(detection): bool(value >= FLYING_SHARE) for detection, value in zip(index.crop_det, share)}

    @staticmethod
    def _switches(index: ClipIndex, track: Track, flying: dict[int, bool]) -> list[tuple[float, bool]]:
        """Moments one tracked bird goes from perched to flying or back, each
        state held for at least two looks a second apart on either side."""
        looks = [(frame, flying[d]) for frame, d in zip(track.frames, track.detections) if d in flying]
        states = [state for _, state in looks]
        found = []
        for at in range(RUN, len(looks) - RUN + 1):
            before, after = states[at - RUN:at], states[at:at + RUN]
            if len(set(before)) == 1 and len(set(after)) == 1 and before[0] != after[0]:
                found.append((round(looks[at][0] / index.fps, 1), after[0]))
        return found

    @staticmethod
    def _raptor_enters(reading: ClipReading, seconds: float) -> float | None:
        """The first second a raptor is read in shot, when the five seconds
        before it had animals in shot and none of them was one."""
        for second in range(5, int(seconds) - int(EDGE_S)):
            if reading.raptor(second, second + 2) >= RAPTOR_SHARE:
                quiet = reading._crops_in(second - 5, second).any() and reading.raptor(second - 5, second) < 0.2
                return float(second) if quiet else None
        return None


_surveyor = None


def _survey(clip: Clip) -> dict:
    global _surveyor
    _surveyor = _surveyor or Surveyor()
    return asdict(_surveyor.survey(clip))


class Summary:
    def __init__(self, rows: list[dict]):
        self.rows = rows

    def line(self, name: str, chosen) -> dict:
        hits = [row for row in self.rows if chosen(row)]
        return {"what": name, "clips": len(hits), "uploaders": len({row["uploader"] for row in hits})}

    def table(self) -> list[dict]:
        steady = lambda row: row["steady"]  # noqa: E731
        return [
            self.line("clips indexed", lambda r: True),
            self.line("a bird tracked somewhere in the clip", lambda r: r["birds_seen"]),
            self.line("no bird tracked at all", lambda r: not r["birds_seen"]),
            self.line("never more than one bird in shot", lambda r: r["most_birds"] == 1),
            self.line("steady camera, no cut", steady),
            self.line("a take-off with 3 s either side", lambda r: r["takeoffs"]),
            self.line("... on a steady camera", lambda r: r["takeoffs"] and steady(r)),
            self.line("a landing with 3 s either side", lambda r: r["landings"]),
            self.line("a bird entering shot mid-clip", lambda r: r["arrivals"]),
            self.line("... on a steady camera", lambda r: r["arrivals"] and steady(r)),
            self.line("a raptor read in shot", lambda r: r["raptor"] >= RAPTOR_SHARE),
            self.line("a raptor entering after 5 s without one", lambda r: r["raptor_enters"] is not None),
            self.line("food read in shot", lambda r: r["food"] >= FOOD_SHARE),
        ]


def main():
    clips = Corpus.load().clips
    run = Run("0129 — survey of the video index", stages=["survey"])
    rows = []
    with run.stage("survey") as stage, ProcessPoolExecutor(24) as pool:
        stage.update(0, total=len(clips))
        for row in pool.map(_survey, clips, chunksize=8):
            rows.append(row)
            if len(rows) % 100 == 0 or len(rows) == len(clips):
                stage.update(len(rows), total=len(clips))
    (OUT_DIR / "survey.json").write_text(json.dumps(rows) + "\n")
    table = Summary(rows).table()
    (HERE / "survey-summary.json").write_text(json.dumps(table, indent=1) + "\n")
    for line in table:
        print(f"{line['clips']:>6}  {line['uploaders']:>5}  {line['what']}")


if __name__ == "__main__":
    main()
