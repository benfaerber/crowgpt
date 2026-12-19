"""The generator's American Crow training bouts, by region and by the call type a head gave each."""

import json
import sqlite3
from collections import Counter, defaultdict

from fingerprints import ROOT  # isort: skip

from drift import region

BOUTS = ROOT / "data" / "crowgpt" / "bouts-6s"
CORPUS = ROOT / "data" / "corvid.db"
SPECIES = "american-crow"
SIX = ("California", "Interior West", "Pacific Northwest", "Midwest", "South", "Northeast")
UTAH = {"south": 37.0, "north": 42.0, "west": -114.05, "east": -109.05}
MAP = {"south": 24.0, "north": 72.0, "west": -170.0, "east": -50.0}
UNLABELLED = "no label"


class Bouts:
    """One row per bout: where its recording was made, who made it, and what the head called it."""

    def __init__(self):
        index = [json.loads(line) for line in (BOUTS / "index.jsonl").read_text().splitlines() if line]
        labels = json.loads((BOUTS / "call_types.json").read_text())["call_types"]
        places = self._places()
        self.rows = [
            (row["recording_id"], labels.get(str(i), UNLABELLED), *places.get(row["recording_id"], (None, None, None)))
            for i, row in enumerate(index)
            if row["species"] == SPECIES
        ]

    @staticmethod
    def _places():
        """Each catalogued recording's place and recordist, by the archive's own reference."""
        found = {}
        with sqlite3.connect(f"file:{CORPUS}?mode=ro", uri=True) as db:
            query = "select source_ref, lat, lng, raw, recordist from recordings where slug = ?"
            for ref, lat, lng, raw, recordist in db.execute(query, (SPECIES,)):
                if lng is None and raw:
                    lng = json.loads(raw).get("lon")
                try:
                    found[str(ref)] = (float(lat), float(lng), recordist)
                except (TypeError, ValueError):
                    found[str(ref)] = (None, None, recordist)
        return found

    @staticmethod
    def _inside(box, lat, lng):
        return box["south"] <= lat <= box["north"] and box["west"] <= lng <= box["east"]

    def _where(self, lat, lng, known):
        if not known:
            return "not in the catalogue now"
        if lat is None:
            return "no place given"
        return region(lat, lng) if self._inside(MAP, lat, lng) else "off the map"

    @staticmethod
    def _tally(rows):
        kinds = Counter(kind for _, kind, *_ in rows)
        labelled = sum(n for kind, n in kinds.items() if kind != UNLABELLED)
        return {
            "bouts": len(rows),
            "recordings": len({rid for rid, *_ in rows}),
            "recordists": len({who for *_, who in rows if who}),
            "by_call_type": dict(kinds.most_common()),
            "alarm_share_of_the_labelled": round(kinds["alarm call"] / labelled, 3) if labelled else None,
        }

    def report(self):
        groups = defaultdict(list)
        for row in self.rows:
            _, _, lat, lng, who = row
            groups[self._where(lat, lng, who is not None or lat is not None)].append(row)
        utah = [r for r in self.rows if r[2] is not None and self._inside(UTAH, r[2], r[3])]
        order = [*SIX, "off the map", "no place given", "not in the catalogue now"]
        return {
            "all": self._tally(self.rows),
            "by_region": {name: self._tally(groups[name]) for name in order},
            "utah": self._tally(utah),
        }
