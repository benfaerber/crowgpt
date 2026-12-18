"""0329's checklists: which outings, and which hexagons of the map, have a Fish Crow on the observer's list."""

import json
import sqlite3
from collections import defaultdict

import numpy as np
from patchgap import ROOT  # isort: skip

from hexvoices import Albers, HexGrid

FISH_CROW = "fiscro"
FEWEST_LISTS = 10


class Checklists:
    BASE = ROOT / "data" / "experiments" / "0329-who-else-was-there"

    def __init__(self):
        catalogue = json.loads((self.BASE / "catalogue.json").read_text())
        self.of_recording = {row["id"]: row["checklist"] for row in catalogue}
        self.complete, self.names = {}, {}
        for path in sorted((self.BASE / "checklists").glob("*.json")):
            found = json.loads(path.read_text())
            self.complete[path.stem] = bool(found.get("allObsReported"))
            self.names[path.stem] = any(o.get("speciesCode") == FISH_CROW for o in found.get("obs", []))
        self.cell = self._cells()
        self.tally = self._tally()

    def _cells(self):
        """Each checklist's hexagon, from where its recordings were made."""
        db = sqlite3.connect(f"file:{ROOT}/data/corvid.db?mode=ro", uri=True)
        where = dict((i, (lat, lng)) for i, lat, lng in db.execute("select id, lat, lng from recordings"))
        db.close()
        spots = defaultdict(list)
        for recording, checklist in self.of_recording.items():
            lat, lng = where.get(recording, (None, None))
            if checklist in self.complete and lat is not None and lng is not None:
                spots[checklist].append((float(lat), float(lng)))
        project, grid = Albers(), HexGrid()
        return {c: grid.cell(*project(*np.mean(s, 0))) for c, s in spots.items()}

    def _tally(self):
        tally = defaultdict(lambda: {"complete": 0, "complete_naming": 0, "naming": 0})
        for checklist, cell in self.cell.items():
            here = tally[cell]
            here["complete"] += self.complete[checklist]
            here["complete_naming"] += self.complete[checklist] and self.names[checklist]
            here["naming"] += self.names[checklist]
        return dict(tally)

    def for_recordings(self, ids):
        """For each recording: is its list on disk, is it complete, does it name a Fish Crow."""
        lists = [self.of_recording.get(int(i)) for i in ids]
        on_disk = np.array([c in self.complete for c in lists])
        complete = np.array([self.complete.get(c, False) for c in lists])
        names = np.array([self.names.get(c, False) for c in lists])
        return on_disk, complete, names

    def kind(self, cells, fewest=FEWEST_LISTS):
        return np.array([self._kind(self.tally.get(tuple(int(v) for v in c)), fewest) for c in cells])

    @staticmethod
    def _kind(found, fewest):
        if found and found["naming"]:
            return "country"
        if found and found["complete"] >= fewest:
            return "clear"
        return "unknown"

    def share(self, cells):
        """Share of a hexagon's complete lists that name a Fish Crow, where it has ten or more."""
        out = []
        for c in cells:
            found = self.tally.get(tuple(int(v) for v in c))
            enough = found and found["complete"] >= FEWEST_LISTS
            out.append(found["complete_naming"] / found["complete"] if enough else np.nan)
        return np.array(out)
