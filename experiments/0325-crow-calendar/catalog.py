"""Which recordings enter, who made them, and where each sits on the two calendars."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from datetime import datetime
from pathlib import Path

import numpy as np

from almanac import SunDay, Zones, aligned_day, stage

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = REPO / "data"
OUT = DATA / "experiments" / HERE.name
INDEX = DATA / "experiments" / "0220-beyond-the-labels" / "index.json"
SECOND = json.loads((OUT / "second_archive.json").read_text())
ARCHIVES = {"macaulay": "macaulay", SECOND["source"]: "second"}
NORTH_AMERICA = (24.0, 62.0, -140.0, -52.0)


def person(name: str | None) -> str | None:
    plain = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", name or "").casefold())
    if plain in ("", "unknown", "anonymous", "anon"):
        return None
    return hashlib.sha256(plain.encode()).hexdigest()[:16]


def half(who: str) -> str:
    digest = hashlib.sha256(f"crow-calendar-{who}".encode()).digest()[0]
    return "development" if digest % 2 else "held_out"


class Catalog:
    """American Crow recordings already decoded and deduplicated by 0220, with dates and places."""

    def __init__(self):
        self.db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        self.observed = self._second_archive_times()
        self.zones = self._zones()

    @staticmethod
    def _second_archive_times() -> dict[int, dict]:
        out = {}
        with (REPO / SECOND["observations"]).open() as stream:
            for line in stream:
                row = json.loads(line)
                marks = {(a.get("controlled_attribute_id"), a.get("controlled_value_id"))
                         for a in row.get("annotations") or [] if (a.get("vote_score") or 0) >= 0}
                out[row["id"]] = {"time": row.get("time_observed_at"), "zone": row.get("observed_time_zone"),
                                  "place": row.get("location"), "marks": sorted(m for m in marks if None not in m)}
        return out

    def _zones(self) -> Zones:
        places, names = [], []
        for row in self.observed.values():
            if row["place"] and row["zone"] and row["zone"].startswith("America/"):
                places.append([float(v) for v in row["place"].split(",")])
                names.append(row["zone"])
        return Zones(np.array(places), names)

    def _moment(self, source: str, raw: dict, lat: float, lng: float) -> float | None:
        """UTC hour of the recording, or of the checklist it belongs to."""
        if source == "macaulay":
            if not raw.get("obsTime"):
                return None
            return self.zones.utc_hour(datetime.fromisoformat(raw["obsDt"]), lat, lng)
        text = (self.observed.get(raw.get("observation_id")) or {}).get("time")
        if not text:
            return None
        moment = datetime.fromisoformat(text)
        return (moment.hour + moment.minute / 60 - moment.utcoffset().total_seconds() / 3600) % 24

    def _age(self, source: str, raw: dict) -> str | None:
        """Age the observer recorded, where one did."""
        if source == "macaulay":
            counts = raw.get("ageSex") or {}
            old = any(counts.get(f"adult{s}Count") for s in ("Female", "Male", "Unknown"))
            young = any(counts.get(f"{a}{s}Count") for a in ("juvenile", "immature")
                        for s in ("Female", "Male", "Unknown"))
        else:
            marks = {tuple(m) for m in (self.observed.get(raw.get("observation_id")) or {}).get("marks", [])}
            old, young = (1, 2) in marks, bool({(1, 8), (1, 16)} & marks)
        return {(True, False): "adult", (False, True): "young", (True, True): "both"}.get((old, young))

    def rows(self) -> list[dict]:
        index = {r["id"]: r for r in json.loads(INDEX.read_text()) if r["species"] == "american-crow"}
        out, seen = [], set()
        query = ("SELECT id, source, recordist, date, lat, lng, file_path, raw FROM recordings "
                 "WHERE slug = 'american-crow' AND downloaded = 1 ORDER BY id")
        for ident, source, name, date, lat, lng, path, raw in self.db.execute(query):
            who = person(name)
            if ident not in index or source not in ARCHIVES or not who or lat is None:
                continue
            if not date or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date) or date[5:7] == "00" or date[8:] == "00":
                continue
            south, north, west, east = NORTH_AMERICA
            if not (south <= lat <= north and west <= lng <= east) or index[ident]["sha"] in seen:
                continue
            seen.add(index[ident]["sha"])
            raw = json.loads(raw)
            day = datetime.fromisoformat(date).timetuple().tm_yday
            sun, hour = SunDay.at(day, lat, lng), self._moment(source, raw, lat, lng)
            aligned = aligned_day(day, lat)
            out.append({
                "id": ident, "archive": ARCHIVES[source], "who": who, "path": path, "sha": index[ident]["sha"],
                "half": half(who) if source == "macaulay" else "second",
                "date": date, "year": int(date[:4]), "day": day, "aligned": aligned, "stage": stage(aligned),
                "lat": lat, "lng": lng, "duration": index[ident]["duration"], "age": self._age(source, raw),
                "phase": sun.phase(hour) if hour is not None and sun else None,
                "after_sunrise": sun.hours_after_sunrise(hour) if hour is not None and sun else None,
            })
        macaulay = {r["who"] for r in out if r["archive"] == "macaulay"}
        return [r for r in out if r["archive"] == "macaulay" or r["who"] not in macaulay]


def load() -> list[dict]:
    return json.loads((OUT / "catalog.json").read_text())


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = Catalog().rows()
    (OUT / "catalog.json").write_text(json.dumps(rows))
    print(len(rows))


if __name__ == "__main__":
    main()
