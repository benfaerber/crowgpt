"""Located American Crow recordings, with the people behind them made distinct."""

import hashlib
import json
import math
import re
import sqlite3
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "data"
OUT = DATA / "experiments" / HERE.name

ARCHIVES = {"macaulay": "A", "inaturalist": "B", "xeno_canto": "C"}
FORMATS = {"mpga": "mp3", "3gp": "m4a"}
MAX_UNCERTAINTY_M = 2000
SELF_SITE_KM = 0.2
COMPANION_DAYS = 2


@dataclass
class Recording:
    id: int
    archive: str
    path: str
    format: str
    lat: float
    lng: float
    day: date
    hour: float | None
    name: str
    account: str
    person: str = ""

    @property
    def season(self):
        return self.day.timetuple().tm_yday


class UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, item):
        self.parent.setdefault(item, item)
        while self.parent[item] != item:
            self.parent[item] = self.parent[self.parent[item]]
            item = self.parent[item]
        return item

    def join(self, a, b):
        self.parent[self.find(a)] = self.find(b)


def normalise(name):
    text = unicodedata.normalize("NFKC", name or "").casefold()
    key = re.sub(r"[\W_]", "", text)
    return None if key in ("", "unknown", "anonymous", "anon") else key


def kilometres(lat1, lng1, lat2, lng2):
    a, b, c, d = (np.radians(v) for v in (lat1, lng1, lat2, lng2))
    h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def parse_day(text):
    try:
        day = date.fromisoformat((text or "")[:10])
    except ValueError:
        return None
    return day if day.year >= 1950 else None


class PreciseLocations:
    """What the second archive says about each observation's coordinates."""

    def __init__(self, path=DATA / "cache" / "inaturalist" / "8021.jsonl"):
        self.by_observation = {}
        for line in path.open():
            row = json.loads(line)
            person = row.get("user") or {}
            self.by_observation[str(row["id"])] = {
                "obscured": bool(row.get("obscured")) or bool(row.get("geoprivacy")),
                "accuracy": row.get("positional_accuracy"),
                "time": row.get("time_observed_at"),
                "names": [person.get("name"), person.get("login")],
            }

    def get(self, observation):
        return self.by_observation.get(observation)


class Catalogue:
    def __init__(self):
        self.dropped = defaultdict(int)
        self.recordings = list(self._load())
        self._identify_people()

    def _load(self):
        precise = PreciseLocations()
        db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        query = """select id, source, source_ref, file_path, lat, lng, date, raw,
                   recordist, recordist_id from recordings
                   where slug = 'american-crow' and downloaded = 1
                   and source in ('macaulay', 'inaturalist', 'xeno_canto') order by id"""
        for row in db.execute(query):
            item = self._parse(row, precise)
            if isinstance(item, str):
                self.dropped[f"{ARCHIVES[row['source']]}: {item}"] += 1
            else:
                yield item
        db.close()

    def _parse(self, row, precise):
        raw = json.loads(row["raw"] or "{}")
        lat, lng = row["lat"], row["lng"]
        names, hour = [row["recordist"]], None
        if row["source"] == "xeno_canto":
            lng = float(raw["lon"]) if raw.get("lon") else None
            hour = self._hour(raw.get("time"))
        if row["source"] == "macaulay":
            hour = self._hour((raw.get("obsDt") or "")[11:16])
            if raw.get("obsTime") is None:
                hour = None
        if row["source"] == "inaturalist":
            detail = precise.get(row["source_ref"].split("/")[0])
            if detail is None:
                return "no location detail"
            if detail["obscured"]:
                return "obscured location"
            if detail["accuracy"] is None or detail["accuracy"] > MAX_UNCERTAINTY_M:
                return "location uncertain or of unknown precision"
            hour = self._hour((detail["time"] or "")[11:16])
            names += detail["names"]
        if lat is None or lng is None:
            return "no coordinates"
        if not (24 < lat < 72 and -170 < lng < -50):
            return "outside the American Crow range"
        day = parse_day(row["date"])
        if day is None:
            return "no date"
        names = [n for n in map(normalise, names) if n]
        if not names:
            return "no recordist"
        path = Path(row["file_path"])
        suffix = path.suffix.lstrip(".").lower()
        return Recording(
            id=row["id"],
            archive=ARCHIVES[row["source"]],
            path=str(path),
            format=FORMATS.get(suffix, suffix),
            lat=float(lat),
            lng=float(lng),
            day=day,
            hour=hour,
            name="|".join(sorted(set(names))),
            account=f"{row['source']}:{row['recordist_id'] or names[0]}",
        )

    @staticmethod
    def _hour(text):
        match = re.fullmatch(r"(\d{1,2}):(\d{2})", text or "")
        return int(match[1]) + int(match[2]) / 60 if match else None

    def _identify_people(self):
        """Join accounts that share a name, or that keep turning up together."""
        people = UnionFind()
        for r in self.recordings:
            for name in r.name.split("|"):
                people.join(r.account, f"name:{name}")
        by_place = defaultdict(list)
        for r in self.recordings:
            by_place[round(r.lat, 1), round(r.lng, 1)].append(r)
        together = defaultdict(set)
        for (x, y), group in by_place.items():
            near = [
                s
                for dx in (-0.1, 0, 0.1)
                for dy in (-0.1, 0, 0.1)
                for s in by_place.get((round(x + dx, 1), round(y + dy, 1)), [])
            ]
            for r in group:
                for s in near:
                    if r.account >= s.account or r.day != s.day:
                        continue
                    if kilometres(r.lat, r.lng, s.lat, s.lng) < 1:
                        together[r.account, s.account].add(r.day)
        self.companions = {k: len(v) for k, v in together.items()}
        for (a, b), days in together.items():
            if len(days) >= COMPANION_DAYS:
                people.join(a, b)
        for r in self.recordings:
            r.person = hashlib.sha256(people.find(r.account).encode()).hexdigest()[:12]
