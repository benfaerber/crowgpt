"""What each outing sounds like: crow windows and crow-free background from
every recording on a checklist. Reads no checklist."""

from __future__ import annotations

import json
import os
from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("DATA_DIR", REPO / "data"))
CACHE = DATA / "experiments" / "0329-who-else-was-there"
WINDOW_FOLDERS = (
    CACHE / "windows",
    DATA / "experiments" / "0119-call-consequences" / "windows",
)
CROW = 0.25
NO_CORVID = 0.05
NO_RAPTOR = 0.1


@dataclass
class Outing:
    checklist: str
    observer: str
    crow: np.ndarray
    background: np.ndarray

    @cached_property
    def crow_mean(self) -> np.ndarray:
        return self.crow.mean(axis=0)

    @cached_property
    def background_mean(self) -> np.ndarray:
        return self.background.mean(axis=0)


class OutingSounds:
    """Every outing with at least one crow window and one background window,
    raptor-free both, for observers left with two or more such outings."""

    def __init__(self, catalogue: Path = CACHE / "catalogue.json"):
        self.recordings = json.loads(catalogue.read_text())

    def load(self) -> list[Outing]:
        crow, background, observer = defaultdict(list), defaultdict(list), {}
        for row in self.recordings:
            windows = self._windows(row["id"])
            if windows is None:
                continue
            quiet = windows["raptor"] < NO_RAPTOR
            calls = quiet & (windows["american_crow"] >= CROW)
            empty = quiet & (windows["corvid"] < NO_CORVID)
            crow[row["checklist"]].append(windows["embedding"][calls])
            background[row["checklist"]].append(windows["embedding"][empty])
            observer[row["checklist"]] = row["observer"]
        outings = [
            Outing(checklist, observer[checklist], np.concatenate(crow[checklist]), np.concatenate(background[checklist]))
            for checklist in observer
        ]
        usable = [outing for outing in outings if len(outing.crow) and len(outing.background)]
        seen = defaultdict(int)
        for outing in usable:
            seen[outing.observer] += 1
        return [outing for outing in usable if seen[outing.observer] >= 2]

    @staticmethod
    def _windows(recording: int) -> dict[str, np.ndarray] | None:
        for folder in WINDOW_FOLDERS:
            path = folder / f"r{recording}.npz"
            if path.exists():
                with np.load(path) as saved:
                    return {name: saved[name] for name in ("american_crow", "corvid", "raptor", "embedding")}
        return None
