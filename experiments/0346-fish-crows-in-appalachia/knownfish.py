"""Recordings the archives file as Fish Crow: what BirdNET hears in them, and how their calls measure."""

import pickle
import sqlite3
import sys
from collections import defaultdict

import numpy as np
from patchgap import NAMES, OUT, ROOT  # isort: skip

from calls import HOP, CallFinder, CallMeter, Loudness
from catalogue import normalise
from extract import EXCERPT, MIN_SECONDS, SR, Detections, Excerpter, decode
from hexvoices import EAST, region
from measure import MEASURED, Excerpt, stored
from outside import Outsiders

FISH, AMERICAN = "Fish Crow", "American Crow"
MEASURES = ("pitch", "duration", "harmonic_contrast")
DRAWS = 4000


class Heard:
    """BirdNET's regions for every recording filed as Fish Crow, stored or made now by the project's analyzer."""

    def __init__(self):
        db = sqlite3.connect(f"file:{ROOT}/data/corvid.db?mode=ro", uri=True)
        self.files = db.execute(
            """select id, file_path, recordist, substr(date, 1, 4), analyzed_at is not null
               from recordings where slug = 'fish-crow' and downloaded = 1 order by id"""
        ).fetchall()
        self.regions = defaultdict(list)
        for rid, a, b, species, confidence in db.execute(
            """select d.recording_id, d.start_seconds, d.end_seconds, d.species, d.confidence
               from detections d join recordings r on r.id = d.recording_id where r.slug = 'fish-crow'"""
        ):
            self.regions[rid].append((a, b, species, confidence))
        db.close()

    def listen_to_the_rest(self):
        sys.path.insert(0, str(ROOT / "analyzer"))
        import birdnet

        for rid, path, _, _, stored_already in self.files:
            if not stored_already:
                self.regions[rid] = [
                    (c["start"], c["end"], c["species"], c["crow_conf"]) for c in birdnet.analyze(path)
                ]


class Listener(Excerpter):
    """0326's cutter and meter on one recording, taking the calls BirdNET gives to one species."""

    def __init__(self):
        super().__init__()
        self.meter = CallMeter()

    @staticmethod
    def spans(regions, species):
        rivals = [(a, b) for a, b, s, c in regions if s != species and c >= Detections.RIVAL]
        return [(a, b) for a, b, s, c in regions if s == species and c >= Detections.SURE and (a, b) not in rivals]

    def hear(self, path, regions):
        y = decode(path)
        if len(y) < MIN_SECONDS * SR or not np.isfinite(y).all():
            return {"refused": "too short"}
        loudness = Loudness(y)
        calls = self.finder.find(loudness)
        bed, _ = self._bed(y, loudness, calls)
        out = {"refused": None if bed is not None else "no quiet gaps"}
        for species in (FISH, AMERICAN):
            mine = [c for c in calls if c.isolated and self._named(c, self.spans(regions, species))]
            out[species] = self._measured(y, loudness, mine) if mine and bed is not None else None
        return out

    def _measured(self, y, loudness, mine):
        start = self._best_window(mine, len(loudness.db))
        kept = [c for c in mine if start <= c.start and c.stop <= start + EXCERPT]
        excerpt = Excerpt(y[start * HOP : (start + EXCERPT) * HOP], [c.peak - start for c in kept], self.finder)
        if not kept or not excerpt.usable:
            return None
        return {"calls": len(excerpt.calls), "measures": np.nanmedian(excerpt.measures(self.meter), 0)}


class FiledAsFishCrow:
    CACHE = OUT / "filed-as-fish-crow.pkl"

    def __init__(self, tick=None):
        if not self.CACHE.exists():
            OUT.mkdir(parents=True, exist_ok=True)
            self.CACHE.write_bytes(pickle.dumps(self._listen(tick or (lambda done, total: None))))
        self.rows = pickle.loads(self.CACHE.read_bytes())

    @staticmethod
    def _listen(tick):
        heard, listener, rows = Heard(), Listener(), []
        heard.listen_to_the_rest()
        for n, (rid, path, recordist, year, stored_already) in enumerate(heard.files, 1):
            regions = heard.regions[rid]
            best = lambda species: max([c for _, _, s, c in regions if s == species], default=0.0)  # noqa: E731
            rows.append(
                {
                    "id": rid,
                    "person": normalise(recordist) or f"unknown-{rid}",
                    "year": int(year) if year and year.isdigit() else None,
                    "heard_before": bool(stored_already),
                    "fish_crow": best(FISH),
                    "american_crow": best(AMERICAN),
                }
                | listener.hear(path, regions)
            )
            tick(n, len(heard.files))
        return rows

    def slipping_through(self):
        """How many would have passed 0326's filter, and how many of those would have yielded a call."""

        def tally(rows):
            passing = [
                r for r in rows if r["american_crow"] >= Detections.SURE and r["fish_crow"] < Detections.FISH_CROW
            ]
            return {
                "recordings": len(rows),
                "fish_crow_named_at_0.25_or_more": sum(r["fish_crow"] >= Detections.FISH_CROW for r in rows),
                "fish_crow_named_at_all": sum(r["fish_crow"] >= Detections.RIVAL for r in rows),
                "american_crow_named_at_0.5_or_more": sum(r["american_crow"] >= Detections.SURE for r in rows),
                "passing_the_filter": len(passing),
                "passing_and_yielding_a_call": sum(r.get(AMERICAN) is not None for r in passing),
            }

        recent = [r for r in self.rows if r["year"] and r["year"] >= 2024]
        return {
            "all": tally(self.rows),
            "recorded_2024_or_later": tally(recent),
            "heard_before_this_experiment": tally([r for r in self.rows if r["heard_before"]]),
            "heard_now_without_location": tally([r for r in self.rows if not r["heard_before"]]),
        }

    def measured(self):
        rows = [r for r in self.rows if r.get(FISH) is not None]
        return np.array([r["person"] for r in rows]), np.stack([r[FISH]["measures"] for r in rows])


class EasternAmericanCrows:
    """Xeno-canto people found in no other archive, east of the plains, as measured."""

    def __init__(self):
        outsiders, done = Outsiders(), stored(MEASURED)
        east = np.array([region(a, b) in EAST for a, b in zip(outsiders.lat, outsiders.lng)])
        rows = [r for r, e in zip(outsiders.rows, east) if e]
        self.person = np.array([r.person for r in rows])
        self.values = np.stack([np.nanmedian(done[r.id]["measures"], 0) for r in rows])


class FishAgainstAmerican:
    """Test 4: Fish Crow minus American Crow on each measure, one value per person, people drawn again."""

    def __init__(self, filed):
        self.fish = self._per_person(*filed.measured())
        american = EasternAmericanCrows()
        self.american = self._per_person(american.person, american.values)
        self.rng = np.random.default_rng(346)

    @staticmethod
    def _per_person(person, values):
        people = np.unique(person)
        return np.stack([np.nanmean(values[person == p], 0) for p in people])

    def report(self):
        out = {"fish_crow_people": len(self.fish), "american_crow_people": len(self.american), "gap": {}}
        for name in MEASURES:
            a, b = self.fish[:, NAMES.index(name)], self.american[:, NAMES.index(name)]
            a, b = a[np.isfinite(a)], b[np.isfinite(b)]
            draws = [
                self.rng.choice(a, len(a)).mean() - self.rng.choice(b, len(b)).mean() for _ in range(DRAWS)
            ]
            low, high = np.percentile(draws, [2.5, 97.5])
            out["gap"][name] = {
                "people": [len(a), len(b)],
                "fish_crow": round(float(a.mean()), 3),
                "american_crow": round(float(b.mean()), 3),
                "gap": [round(float(v), 3) for v in (a.mean() - b.mean(), low, high)],
            }
        return out
