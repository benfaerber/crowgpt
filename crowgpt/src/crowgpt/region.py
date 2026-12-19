"""American Crow recording locations as optional generator prefix tokens.

Use the boundaries in experiment 0326 and the outer box from 0624. The
catalogue key is source_ref, not its integer row id. Keep only the region
in the mapping so the generator never needs coordinates or recordist names.
"""

import json
import sqlite3
from contextlib import closing
from pathlib import Path

SPECIES = "american-crow"
REGIONS = ("California", "Interior West", "Pacific Northwest", "Midwest", "South", "Northeast")
UNKNOWN = "unknown"


def region(lat, lng):
    """0326's six regions, with missing and off-map points left unknown."""
    try:
        lat, lng = float(lat), float(lng)
    except (TypeError, ValueError):
        return UNKNOWN
    if not (24 <= lat <= 72 and -170 <= lng <= -50):
        return UNKNOWN
    if (lat < 42 and lng < -120) or (lat < 36 and lng < -114.5):
        return "California"
    if lng < -121 and lat >= 42:
        return "Pacific Northwest"
    if lng < -102:
        return "Interior West"
    if lat < 37:
        return "South"
    return "Midwest" if lng < -83 else "Northeast"


class Regions:
    """One assignment per American Crow recording. Other species use unknown."""

    names = (*REGIONS, UNKNOWN)

    def __init__(self, mapping):
        if not set(mapping.values()).issubset(self.names):
            raise ValueError("unrecognised region in recording map")
        self.mapping = mapping

    def assign(self, recording_id, species=SPECIES):
        if species != SPECIES:
            return UNKNOWN
        return self.mapping.get(str(recording_id), UNKNOWN)

    @classmethod
    def from_catalogue(cls, path):
        mapping = {}
        query = "SELECT source_ref, lat, lng, raw FROM recordings WHERE slug = ?"
        uri = Path(path).resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            for ref, lat, lng, raw in db.execute(query, (SPECIES,)):
                if ref is None:
                    continue
                if lng is None and raw:
                    try:
                        data = json.loads(raw)
                    except json.JSONDecodeError:
                        data = None
                    if isinstance(data, dict):
                        lng = data.get("lon")
                name = region(lat, lng)
                key = str(ref)
                # Two conflicting locations for the same reference are ambiguous.
                mapping[key] = name if mapping.get(key, name) == name else UNKNOWN
        return cls(mapping)

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"names": self.names, "mapping": self.mapping}, sort_keys=True))
        return path

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text())
        if tuple(data["names"]) != cls.names:
            raise ValueError("region vocabulary does not match the recording map")
        return cls(data["mapping"])
