"""Audit of 0346: an independent reading of the sample, the map, the checklists and the contrast.

Nothing here imports 0346's own modules. The cached tables of 0331 and 0344 are read as plain pickles.
"""

import json
import pickle
import sqlite3
from collections import defaultdict
from pathlib import Path

import numpy as np

AUDIT = Path(__file__).resolve().parent
STUDY = AUDIT.parent
ROOT = STUDY.parents[1]
DATA = ROOT / "data"
LISTS = DATA / "experiments" / "0329-who-else-was-there"
PITCH_COLUMN = 2
PATCH, AROUND = 3, (2, 5)
DRAWS = 4000


def database():
    return sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)


class AuditAlbers:
    """Spherical Albers equal-area conic, kilometres, with its inverse."""

    RADIUS = 6371.0

    def __init__(self, south=29.5, north=45.5, lat=38.0, lng=-96.0):
        p1, p2, p0 = np.radians([south, north, lat])
        self.n = 0.5 * (np.sin(p1) + np.sin(p2))
        self.big_c = np.cos(p1) ** 2 + 2 * self.n * np.sin(p1)
        self.lng0 = np.radians(lng)
        self.rho0 = self._rho(p0)

    def _rho(self, phi):
        return self.RADIUS * np.sqrt(self.big_c - 2 * self.n * np.sin(phi)) / self.n

    def forward(self, lat, lng):
        rho = self._rho(np.radians(lat))
        theta = self.n * (np.radians(lng) - self.lng0)
        return rho * np.sin(theta), self.rho0 - rho * np.cos(theta)

    def inverse(self, x, y):
        rho = np.hypot(x, self.rho0 - y)
        theta = np.arctan2(x, self.rho0 - y)
        phi = np.arcsin((self.big_c - (rho * self.n / self.RADIUS) ** 2) / (2 * self.n))
        return float(np.degrees(phi)), float(np.degrees(self.lng0 + theta / self.n))


class AuditHexes:
    """Pointy-topped hexagons in axial coordinates; a point goes to the nearest centre, found by search."""

    def __init__(self, size=105.0):
        self.size = size

    def centre(self, q, r):
        return self.size * np.sqrt(3) * (q + r / 2), self.size * 1.5 * r

    def cell(self, x, y):
        r0 = int(np.floor(y / (1.5 * self.size)))
        q0 = int(np.floor(x / (np.sqrt(3) * self.size) - r0 / 2))
        best, found = np.inf, None
        for dr in (-1, 0, 1, 2):
            for dq in (-2, -1, 0, 1, 2):
                cx, cy = self.centre(q0 + dq, r0 + dr)
                away = (cx - x) ** 2 + (cy - y) ** 2
                if away < best:
                    best, found = away, (q0 + dq, r0 + dr)
        return found


class AuditPieces:
    """0344's committed six-piece map: a hexagon belongs to the piece of the nearest hexagon on the chart."""

    def __init__(self, hexes):
        chart = json.loads((ROOT / "experiments" / "0344-pitch-regions" / "map-6.json").read_text())["hexagons"]
        self.on_chart = {(h["q"], h["r"]): h["group"] for h in chart}
        self.centres = np.array([hexes.centre(h["q"], h["r"]) for h in chart])
        self.group = np.array([h["group"] for h in chart])
        self.hexes = hexes

    def of(self, cell):
        if cell in self.on_chart:
            return self.on_chart[cell]
        x, y = self.hexes.centre(*cell)
        return int(self.group[np.hypot(self.centres[:, 0] - x, self.centres[:, 1] - y).argmin()])


class AuditSample:
    """The 8,759 recordings of 0331's table with 0344's archive tags, placed on the map again from lat and lng."""

    def __init__(self):
        table = pickle.loads((DATA / "experiments" / "0331-regional-voices" / "recordings.pkl").read_bytes())
        self.ids, self.person = table["ids"], table["person"]
        self.lat, self.lng, self.state = table["lat"], table["lng"], table["state"]
        self.pitch, self.raw_pitch = table["calls"][:, PITCH_COLUMN], table["raw"][:, PITCH_COLUMN]
        self.borrowed = [twin[:, PITCH_COLUMN] for twin in table["borrowed"]]
        self.archive = pickle.loads((DATA / "experiments" / "0344-pitch-regions" / "archive.pkl").read_bytes())
        self.albers, self.hexes = AuditAlbers(), AuditHexes()
        self.cells = [self.hexes.cell(*self.albers.forward(a, b)) for a, b in zip(self.lat, self.lng)]
        self.cells_agree = int(sum(tuple(c) == mine for c, mine in zip(table["cell"], self.cells)))
        self.pieces = AuditPieces(self.hexes)
        self.piece = np.array([self.pieces.of(c) for c in self.cells])
        self.off_chart = sorted({c for c, p in zip(self.cells, self.piece) if c not in self.pieces.on_chart})
        self.patch, self.around = self.piece == PATCH, np.isin(self.piece, AROUND)
        self.cell_key = np.array([f"{q}:{r}" for q, r in self.cells])

    def centre_latlng(self, cell):
        return self.albers.inverse(*self.hexes.centre(*cell))


class AuditContrast:
    """One side minus the other: recordings to person-and-hexagon, then to person, people drawn again."""

    def __init__(self, sample, seed=20261218, draws=DRAWS):
        self.sample, self.seed, self.draws = sample, seed, draws

    def _people(self, values, mask):
        s = self.sample
        by_place = defaultdict(list)
        for i in np.flatnonzero(mask):
            by_place[s.person[i], s.cell_key[i]].append(values[i])
        by_person = defaultdict(list)
        for (person, _), found in by_place.items():
            by_person[person].append(np.mean(found))
        return {person: float(np.mean(found)) for person, found in by_person.items()}

    def gap(self, values, here, there, keep=None, archive="both", by_recording=False):
        s = self.sample
        use = np.isfinite(values) if keep is None else keep & np.isfinite(values)
        if archive != "both":
            use = use & (s.archive == archive)
        if by_recording:
            sides = [self._plain(values, use & m) for m in (here, there)]
        else:
            sides = [self._people(values, use & m) for m in (here, there)]
        names = sorted(set(sides[0]) | set(sides[1]))
        table = np.array([[side.get(p, np.nan) for p in names] for side in sides])
        counts = [int(np.isfinite(row).sum()) for row in table]
        if min(counts) < 5:
            return {"people": counts, "gap": None}
        rng = np.random.default_rng(self.seed)
        pick = rng.integers(0, len(names), (self.draws, len(names)))
        with np.errstate(invalid="ignore"):
            drawn = np.nanmean(table[0][pick], 1) - np.nanmean(table[1][pick], 1)
        low, high = np.nanpercentile(drawn, [2.5, 97.5])
        return {
            "people": counts,
            "gap": round(float(np.nanmean(table[0]) - np.nanmean(table[1])), 3),
            "low": round(float(low), 3),
            "high": round(float(high), 3),
        }

    def _plain(self, values, mask):
        by_person = defaultdict(list)
        for i in np.flatnonzero(mask):
            by_person[self.sample.person[i]].append(values[i])
        return {p: float(np.mean(v)) for p, v in by_person.items()}

    def patch_gap(self, values, keep=None, archives=("A", "B", "both")):
        s = self.sample
        return {a: self.gap(values, s.patch, s.around, keep, a) for a in archives}


class AuditLists:
    """Every checklist on disk read afresh: complete or not, which crow entries it carries, and its hexagon."""

    FISH, SLASH, SPUH, EITHER_RAVEN = "fiscro", "y00414", "crow", "y00639"

    def __init__(self, sample):
        self.sample = sample
        catalogue = json.loads((LISTS / "catalogue.json").read_text())
        self.list_of = {int(row["id"]): row["checklist"] for row in catalogue}
        self.observer_of = {row["checklist"]: row["observer"] for row in catalogue}
        self.lists = {}
        for path in sorted((LISTS / "checklists").glob("*.json")):
            found = json.loads(path.read_text())
            codes = {o.get("speciesCode") for o in found.get("obs", [])}
            self.lists[path.stem] = {
                "complete": found.get("allObsReported") is True,
                "fish": self.FISH in codes,
                "slash": self.SLASH in codes,
                "spuh": self.SPUH in codes,
                "loc": found.get("locId"),
                "state": found.get("subnational1Code"),
                "sub_id": found.get("subId"),
            }
        self._place()

    def _place(self):
        db = database()
        where = {i: (lat, lng) for i, lat, lng in db.execute("select id, lat, lng from recordings")}
        db.close()
        spots = defaultdict(list)
        for recording, checklist in self.list_of.items():
            lat, lng = where.get(recording, (None, None))
            if checklist in self.lists and lat is not None and lng is not None:
                spots[checklist].append((float(lat), float(lng)))
        s = self.sample
        self.cell, self.straddling = {}, 0
        for checklist, found in spots.items():
            each = {s.hexes.cell(*s.albers.forward(a, b)) for a, b in found}
            self.straddling += len(each) > 1
            lat, lng = np.mean(found, 0)
            self.cell[checklist] = s.hexes.cell(*s.albers.forward(lat, lng))
        self.unplaced = len(self.lists) - len(self.cell)

    def tally(self, doubtful=()):
        """Per hexagon: complete lists, lists naming a Fish Crow, and lists carrying any of the doubtful entries."""
        out = defaultdict(lambda: {"complete": 0, "naming": 0, "complete_naming": 0, "doubt": 0, "observers": set(), "locs": set()})
        for checklist, cell in self.cell.items():
            found, here = self.lists[checklist], out[cell]
            here["complete"] += found["complete"]
            here["naming"] += found["fish"]
            here["complete_naming"] += found["complete"] and found["fish"]
            here["doubt"] += any(found[k] for k in doubtful)
            if found["complete"]:
                here["observers"].add(self.observer_of.get(checklist))
                here["locs"].add(found["loc"])
        return dict(out)

    def kinds(self, fewest=10, doubtful=()):
        tally = self.tally(doubtful)
        out = {}
        for cell, found in tally.items():
            if found["naming"] or found["doubt"]:
                out[cell] = "country"
            elif found["complete"] >= fewest:
                out[cell] = "clear"
            else:
                out[cell] = "unknown"
        return out

    def kind_of_recordings(self, fewest=10, doubtful=()):
        kinds = self.kinds(fewest, doubtful)
        return np.array([kinds.get(c, "unknown") for c in self.sample.cells])

    def outings(self, doubtful=()):
        """Per sample recording: list on disk, complete, names a Fish Crow (or a doubtful crow entry)."""
        on_disk, complete, names = [], [], []
        for i in self.sample.ids:
            found = self.lists.get(self.list_of.get(int(i)))
            on_disk.append(found is not None)
            complete.append(bool(found and found["complete"]))
            names.append(bool(found and (found["fish"] or any(found[k] for k in doubtful))))
        return np.array(on_disk), np.array(complete), np.array(names)


class AuditHeard:
    """BirdNET's stored detections for American Crow recordings: the best Fish Crow confidence in each."""

    def __init__(self):
        db = database()
        self.best_fish = defaultdict(float)
        self.best_american = defaultdict(float)
        query = """select d.recording_id, d.species, max(d.confidence) from detections d
                   join recordings r on r.id = d.recording_id
                   where r.slug = 'american-crow' group by d.recording_id, d.species"""
        for rid, species, confidence in db.execute(query):
            if species == "Fish Crow":
                self.best_fish[rid] = confidence
            if species == "American Crow":
                self.best_american[rid] = confidence
        self.floor = db.execute("select min(confidence) from detections").fetchone()[0]
        db.close()

    def none_heard(self, ids):
        return np.array([self.best_fish.get(int(i), 0.0) == 0.0 for i in ids])
