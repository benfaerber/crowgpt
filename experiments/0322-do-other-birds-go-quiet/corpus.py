"""What 0321 already scanned, seen as crow bouts and crow-free stretches."""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / "0321-when-a-raptor-starts"))

from birds import RangeModel, Species  # noqa: E402
from events import Recordings  # noqa: E402
from scan import DATA_DIR, EMBEDDINGS, SR, TIMELINES, Run  # noqa: E402, F401

OUT = DATA_DIR / "experiments" / HERE.name
HOP_S, WINDOW_S = 1.5, 3.0
SIDE_WINDOWS = 3
MAX_BOUT_WINDOWS = 8
CROW_FREE, CROW_SURE = 0.1, 0.5
TEST_SLUG, SKIPPED_SLUG = "american-crow", "eurasian-jackdaw"


@dataclass(frozen=True)
class Stretch:
    first: int
    last: int


class CrowTrack:
    """The highest Corvus score in every 3 s window of one recording."""

    def __init__(self, scores: np.ndarray):
        self.scores = scores

    @classmethod
    def read(cls, line, species: Species) -> "CrowTrack":
        scores = np.zeros(len(line["start"]))
        for prefix in ("faint_", ""):
            mine = species.corvus[line[f"{prefix}species"]]
            np.maximum.at(scores, line[f"{prefix}window"][mine], line[f"{prefix}confidence"][mine])
        return cls(scores)

    def runs(self, flags: np.ndarray) -> list[Stretch]:
        edges = np.diff(np.r_[0, flags.astype(int), 0])
        return [Stretch(int(a), int(b) - 1) for a, b in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1))]

    def bouts(self) -> list[Stretch]:
        free = self.scores < CROW_FREE
        found = []
        for run in self.runs(~free):
            before, after = free[max(0, run.first - SIDE_WINDOWS):run.first], free[run.last + 1:][:SIDE_WINDOWS]
            if (len(before) == len(after) == SIDE_WINDOWS and before.all() and after.all()
                    and run.last - run.first < MAX_BOUT_WINDOWS
                    and self.scores[run.first:run.last + 1].max() >= CROW_SURE):
                found.append(run)
        return found

    def quiet(self) -> list[tuple[float, float]]:
        return [(r.first * HOP_S, r.last * HOP_S + WINDOW_S) for r in self.runs(self.scores < CROW_FREE)]


class Corpus:
    """Recordings with at least one crow bout, split into development and test people."""

    def __init__(self):
        self.species = Species()
        self.range = RangeModel()
        self.recordings = Recordings()

    def ids(self) -> list[int]:
        return sorted(int(p.stem[1:]) for p in TIMELINES.glob("r*.npz"))

    def line(self, rid: int):
        return np.load(TIMELINES / f"r{rid}.npz")

    def expected_songbirds(self, rid: int) -> np.ndarray | None:
        place = self.recordings.place(rid)
        if place is None:
            return None
        likely = self.range.best(round(place[0], 1), round(place[1], 1)) >= RangeModel.EXPECTED
        return self.species.songbird & likely

    def survey(self) -> dict[str, list[int]]:
        """Recording ids by half, one copy of each decoded audio, counting why others fall out."""
        path = OUT / "survey.json"
        if path.exists():
            return json.loads(path.read_text())
        found, seen, tally = {"test": [], "development": []}, set(), {}
        for rid in self.ids():
            line, slug = self.line(rid), self.recordings.slug(rid)
            if slug == SKIPPED_SLUG or str(line["audio_md5"]) in seen:
                tally["duplicate or skipped"] = tally.get("duplicate or skipped", 0) + 1
                continue
            seen.add(str(line["audio_md5"]))
            if not CrowTrack.read(line, self.species).bouts():
                continue
            if self.recordings.place(rid) is None:
                tally["no coordinates"] = tally.get("no coordinates", 0) + 1
                continue
            found["test" if slug == TEST_SLUG else "development"].append(rid)
        tested = {self.recordings.person(r) for r in found["test"]}
        found["development"] = [r for r in found["development"] if self.recordings.person(r) not in tested]
        OUT.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({**found, "tally": tally}))
        return found
