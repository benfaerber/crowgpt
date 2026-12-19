"""How many crow recordings, recordists and well-covered squares the corpus holds for Germany and the UK, beside what the American map stood on."""

import json
import sqlite3
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "0326-do-neighbours-sound-alike"))
sys.path.insert(0, str(HERE.parent / "0330-crow-sound-map"))

from catalogue import ARCHIVES  # noqa: E402
from outlines import inside, rings  # noqa: E402

WORLD = ROOT / "data" / "research" / "map-outlines" / "ne_50m_admin_0_countries.geojson"
USED = HERE.parent / "0349-fingerprint-regions" / "results.json"
STATS = ROOT / "promo" / "stats.json"
SQUARE_KM = 100
KM_PER_DEGREE = 111.2
EUROPE = (35, 72, -12, 35)
NORTH_AMERICA = (24, 72, -170, -50)
SPECIES = {
    "carrion-crow": "Carrion Crow",
    "western-carrion-crow": "Carrion Crow",
    "hooded-crow": "Hooded Crow",
    "western-hooded-crow": "Hooded Crow",
    "rook": "Rook",
    "western-rook": "Rook",
    "eurasian-jackdaw": "Eurasian Jackdaw",
    "common-raven": "Common Raven",
    "american-crow": "American Crow",
}
COUNTRIES = ("Germany", "United Kingdom", "Ireland", "France")
PLACES_ON_THE_AMERICAN_MAP = {"Florida": "accent.florida.people", "The far Northeast": "accent.northeast.people"}


@dataclass
class Row:
    archive: str
    species: str
    lat: float
    lng: float
    who: tuple
    audio: bool

    def within(self, box):
        south, north, west, east = box
        return south < self.lat < north and west < self.lng < east

    @property
    def square(self):
        return (
            int(self.lng * np.cos(np.radians(self.lat)) * KM_PER_DEGREE // SQUARE_KM),
            int(self.lat * KM_PER_DEGREE // SQUARE_KM),
        )


class Corpus:
    """Every catalogued recording of the species asked for that says where it was made."""

    def __init__(self):
        self.rows, self.unplaced = [], Counter()
        db = sqlite3.connect(f"file:{ROOT}/data/corvid.db?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        marks = ",".join("?" * len(SPECIES))
        query = f"""select source, slug, lat, lng, raw, recordist, recordist_id, downloaded
                    from recordings where slug in ({marks}) order by id"""
        for found in db.execute(query, list(SPECIES)):
            row = self._row(found)
            if row is None:
                self.unplaced[SPECIES[found["slug"]]] += 1
            else:
                self.rows.append(row)
        db.close()

    @staticmethod
    def _row(found):
        archive = ARCHIVES.get(found["source"], "other")
        lat, lng = found["lat"], found["lng"]
        if archive == "C":
            raw = json.loads(found["raw"] or "{}")
            lat = float(raw["lat"]) if raw.get("lat") else lat
            lng = float(raw["lon"]) if raw.get("lon") else None
        if lat is None or lng is None:
            return None
        who = (found["source"], found["recordist_id"] or found["recordist"])
        return Row(archive, SPECIES[found["slug"]], lat, lng, who, bool(found["downloaded"]))

    def of(self, species, box):
        return [r for r in self.rows if r.species == species and r.within(box)]


class Borders:
    def __init__(self):
        features = json.loads(WORLD.read_text())["features"]
        self.shapes = {f["properties"]["ADMIN"]: rings(f["geometry"]) for f in features}

    def holds(self, country, row):
        return bool(sum(inside(ring, row.lng, row.lat) for ring in self.shapes[country]) % 2)


class Tally:
    """What a set of catalogued recordings amounts to, counted by recordist."""

    def __init__(self, rows):
        self.rows = rows

    def report(self):
        people = Counter(r.who for r in self.rows)
        heard = {r.who for r in self.rows if r.audio}
        squares = defaultdict(set)
        for r in self.rows:
            squares[r.square].add(r.who)
        crowd = [len(v) for v in squares.values()]
        return {
            "recordings": len(self.rows),
            "with_audio_on_disk": sum(r.audio for r in self.rows),
            "by_archive": dict(sorted(Counter(r.archive for r in self.rows).items())),
            "recordists": len(people),
            "recordists_with_audio": len(heard),
            "share_held_by_the_busiest_recordist": round(max(people.values()) / len(self.rows), 3) if people else None,
            "squares_100km_with_a_recordist": len(crowd),
            "squares_with_3_or_more": sum(n >= 3 for n in crowd),
            "squares_with_8_or_more": sum(n >= 8 for n in crowd),
        }


class Yardstick:
    """What the American map stood on, and what the smallest gap two groups of recordists could show."""

    def __init__(self, corpus):
        rows = [r for r in corpus.of("American Crow", NORTH_AMERICA) if r.archive in "AB" and r.audio]
        self.catalogued = Tally(rows).report()
        self.used = json.loads(USED.read_text())["counts"]
        figures = json.loads(STATS.read_text())["figures"]
        self.places = {name: figures[key]["value"] for name, key in PLACES_ON_THE_AMERICAN_MAP.items()}
        self.spread = figures["accent.within"]["value"] / (0.6745 * np.sqrt(2))

    @property
    def kept(self):
        """Share of catalogued recordings, and of recordists, that the American analysis kept."""
        return (
            self.used["recordings"] / self.catalogued["recordings"],
            self.used["recordists"] / self.catalogued["recordists"],
        )

    def smallest_gap(self, first, second):
        """Semitones two groups must differ by to be found four times in five, if their recordists vary as American ones do."""
        return round(float(2.8 * self.spread * np.sqrt(1 / first + 1 / second)), 2)

    def report(self):
        recordings, recordists = self.kept
        return {
            "american_crow_catalogued_with_audio": self.catalogued,
            "american_crow_kept_by_0326": {"recordings": self.used["recordings"], "recordists": self.used["recordists"]},
            "share_of_recordings_kept": round(recordings, 3),
            "share_of_recordists_kept": round(recordists, 3),
            "recordists_behind_a_named_place": self.places,
            "spread_between_recordists_semitones": round(float(self.spread), 2),
        }


class Study:
    def __init__(self):
        self.corpus, self.borders = Corpus(), Borders()
        self.yardstick = Yardstick(self.corpus)

    def by_country(self, species):
        rows = self.corpus.of(species, EUROPE)
        out = {country: Tally([r for r in rows if self.borders.holds(country, r)]).report() for country in COUNTRIES}
        out["all of Europe"] = Tally(rows).report()
        return out

    def report(self):
        found = {species: self.by_country(species) for species in sorted(set(SPECIES.values()) - {"American Crow"})}
        crows = found["Carrion Crow"]
        kept = self.yardstick.kept[1]
        germany, britain = (crows[c]["recordists_with_audio"] for c in ("Germany", "United Kingdom"))
        return {
            "europe": found,
            "no_coordinates": dict(self.corpus.unplaced),
            "yardstick": self.yardstick.report(),
            "germany_against_the_uk_carrion_crow": {
                "recordists_with_audio": [germany, britain],
                "if_kept_at_the_american_rate": [round(germany * kept), round(britain * kept)],
                "smallest_gap_semitones_if_all_are_kept": self.yardstick.smallest_gap(germany, britain),
                "smallest_gap_semitones_at_the_american_rate": self.yardstick.smallest_gap(germany * kept, britain * kept),
            },
        }


if __name__ == "__main__":
    report = Study().report()
    (HERE / "results.json").write_text(json.dumps(report, indent=1) + "\n")
    for species, places in report["europe"].items():
        for place, t in places.items():
            print(
                f"{species:17s} {place:15s} {t['recordings']:5d} rec, {t['with_audio_on_disk']:5d} with audio, "
                f"{t['recordists']:4d} recordists, squares 3+ {t['squares_with_3_or_more']:3d}, 8+ {t['squares_with_8_or_more']:3d}, "
                f"busiest {t['share_held_by_the_busiest_recordist']}, {t['by_archive']}"
            )
    print(json.dumps(report["yardstick"], indent=1))
    print(json.dumps(report["germany_against_the_uk_carrion_crow"], indent=1))
