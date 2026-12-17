"""What the observer reported on an outing."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import datetime
from functools import cached_property
from pathlib import Path

from outings import CACHE

RAPTOR_FAMILIES = {"Osprey", "Hawks, Eagles, and Kites", "Barn-Owls", "Owls", "Falcons and Caracaras"}
CROW = "amecro"
TIGHT_HOURS = 0.5
TIGHT_KM = 1.0


@dataclass(frozen=True)
class Report:
    crows: int | None
    raptor: bool
    complete: bool
    hours: float | None
    km: float
    species: int
    month: int
    hour: float

    @property
    def tight(self) -> bool:
        return self.complete and self.hours is not None and self.hours <= TIGHT_HOURS and self.km <= TIGHT_KM

    def circumstances(self) -> list[float]:
        season, clock = 2 * math.pi * self.month / 12, 2 * math.pi * self.hour / 24
        return [
            math.log1p(self.crows or 0), float(self.crows is None), math.log1p(self.hours or 0),
            math.log1p(self.km), math.log1p(self.species),
            math.sin(season), math.cos(season), math.sin(clock), math.cos(clock),
        ]


class ReportReader:
    def __init__(self, folder: Path = CACHE / "checklists", taxonomy: Path = CACHE / "taxonomy.json"):
        self.folder = folder
        self.taxonomy = taxonomy

    @cached_property
    def raptors(self) -> set[str]:
        species = json.loads(self.taxonomy.read_text())
        return {row["speciesCode"] for row in species if row.get("familyComName") in RAPTOR_FAMILIES}

    def read(self, checklist: str) -> Report | None:
        path = self.folder / f"{checklist}.json"
        if not path.exists():
            return None
        raw = json.loads(path.read_text())
        seen = {row["speciesCode"]: str(row.get("howManyStr", "")) for row in raw["obs"]}
        when = datetime.fromisoformat(raw["obsDt"] if raw.get("obsTimeValid") else f"{raw['obsDt'][:10]} 12:00")
        crows = next((count for code, count in seen.items() if code.startswith(CROW)), "")
        return Report(
            crows=int(crows) if crows.isdigit() else None,
            raptor=any(code in self.raptors for code in seen),
            complete=bool(raw.get("allObsReported")),
            hours=raw.get("durationHrs"),
            km=raw.get("effortDistanceKm") or 0.0,
            species=len(seen),
            month=when.month,
            hour=when.hour + when.minute / 60,
        )
