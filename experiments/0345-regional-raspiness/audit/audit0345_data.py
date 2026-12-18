"""The audit's own view of 0331's recordings: one row per recording with everything a check needs."""

import json
import os
import pickle
import sqlite3
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "data"
sys.path.insert(0, str(ROOT / "experiments" / "0331-regional-voices"))

from hexvoices import NAMES, Recordings, region  # noqa: E402

from measure import MEASURED, extracted, stored  # noqa: E402

HARMONIC = NAMES.index("harmonic_contrast")
ARCHIVE_TAGS = DATA / "experiments" / "0344-pitch-regions" / "archive.pkl"
ARCHIVES = ("A", "B")
WEST_REGIONS, EAST_REGIONS = ("California", "Interior West"), ("Midwest", "South", "Northeast")
COAST = "Pacific Northwest"
FAR_NORTHEAST = {
    "Maine", "New Hampshire", "Vermont", "Massachusetts", "Rhode Island", "Connecticut",
    "New Brunswick", "Nova Scotia", "Prince Edward Island", "Québec", "Quebec",
}
SUFFIX_FORMATS = {"mpga": "mp3", "3gp": "m4a"}
CACHES = Path(os.environ.get("AUDIT0345_CACHE", DATA / "experiments" / "0345-regional-raspiness" / "audit"))
CACHE = CACHES / "audit0345_rows.pkl"


class AuditRows:
    """Every recording of the study, with its place, archive, conditions and file facts."""

    def __init__(self):
        if not CACHE.exists():
            CACHES.mkdir(parents=True, exist_ok=True)
            CACHE.write_bytes(pickle.dumps(self._read()))
        for name, value in pickle.loads(CACHE.read_bytes()).items():
            setattr(self, name, value)

    @staticmethod
    def _read():
        r = Recordings()
        archive = pickle.loads(ARCHIVE_TAGS.read_bytes())
        done, cut = stored(MEASURED), extracted()
        db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        facts = {
            row[0]: row[1:]
            for row in db.execute(
                "select id, date, file_path, bytes, duration_seconds, raw from recordings where slug = 'american-crow'"
            )
        }
        db.close()
        ids = [int(i) for i in r.ids]
        suffix = [Path(facts[i][1]).suffix.lstrip(".").lower() for i in ids]
        return {
            "ids": np.array(ids),
            "person": np.asarray(r.person),
            "lat": np.asarray(r.lat, float),
            "lng": np.asarray(r.lng, float),
            "cell": np.asarray(r.cell),
            "state": np.asarray(r.state),
            "archive": np.asarray(archive),
            "raw": np.asarray(r.raw, float),
            "clean": np.asarray(r.calls, float),
            "borrowed": [np.asarray(t, float) for t in r.borrowed],
            "region": np.array([region(a, b) for a, b in zip(r.lat, r.lng)]),
            "snr": np.array([done[i]["snr"] for i in ids]),
            "calls": np.array([len(done[i]["measures"]) for i in ids]),
            "noise": np.array([float(np.percentile(cut[i]["trace"], 20)) for i in ids]),
            "bed": np.stack([done[i]["bed"] for i in ids]),
            "format": np.array([SUFFIX_FORMATS.get(s, s) for s in suffix]),
            "date": np.array([facts[i][0][:10] for i in ids]),
            "bytes": np.array([facts[i][2] or 0 for i in ids], float),
            "seconds": np.array([facts[i][3] or 0 for i in ids], float),
            "hour_known": np.array([AuditRows._has_hour(facts[i][4]) for i in ids]),
        }

    @staticmethod
    def _has_hour(raw):
        try:
            return json.loads(raw or "{}").get("obsTime") is not None
        except ValueError:
            return False

    def __len__(self):
        return len(self.ids)

    @property
    def month(self):
        return np.array([int(d[5:7]) for d in self.date])

    @property
    def year(self):
        return np.array([int(d[:4]) for d in self.date])

    @property
    def west(self):
        return np.isin(self.region, WEST_REGIONS)

    @property
    def east(self):
        return np.isin(self.region, EAST_REGIONS)

    @property
    def coast(self):
        return self.region == COAST

    @property
    def far_northeast(self):
        return self.east & np.isin(self.state, list(FAR_NORTHEAST))

    @property
    def harmonic(self):
        return self.clean[:, HARMONIC]

    @property
    def harmonic_raw(self):
        return self.raw[:, HARMONIC]

    def measure(self, name, raw=False):
        return (self.raw if raw else self.clean)[:, NAMES.index(name)]

    def only_in(self, archive):
        elsewhere = set(self.person[self.archive != archive])
        fresh = np.array([p not in elsewhere for p in self.person])
        return (self.archive == archive) & fresh

    def in_both(self):
        both = set(self.person[self.archive == "A"]) & set(self.person[self.archive == "B"])
        return np.array([p in both for p in self.person])

    def planned_pairs(self):
        return {
            "West against East": (self.west, self.east),
            "coast against West": (self.coast, self.west),
            "coast against East": (self.coast, self.east),
            "far Northeast against rest of East": (self.far_northeast, self.east & ~self.far_northeast),
        }


class PersonGap:
    """People's averages in one place minus people's averages in another, people drawn again."""

    def __init__(self, person, values, here, there, draws=2000, seed=1):
        have = np.isfinite(values)
        person, values, here, there = person[have], values[have], here[have], there[have]
        _, who = np.unique(person, return_inverse=True)
        count = who.max() + 1 if len(who) else 0
        self.sides = [self._means(who, values, mask, count) for mask in (here, there)]
        self.people = [int(np.isfinite(s).sum()) for s in self.sides]
        self.count, self.draws, self.seed = count, draws, seed

    @staticmethod
    def _means(who, values, mask, count):
        seen = np.bincount(who[mask], minlength=count)
        total = np.bincount(who[mask], values[mask], count)
        return np.where(seen > 0, total / np.maximum(seen, 1), np.nan)

    def _gap(self, rows):
        a, b = (np.nanmean(s[rows], -1) for s in self.sides)
        return a - b

    def first_side(self):
        """The average of people's averages on the first side alone, for values that are already differences."""
        side = self.sides[0]
        pick = np.random.default_rng(self.seed).integers(0, self.count, (self.draws, self.count))
        with np.errstate(all="ignore"):
            low, high = np.nanpercentile(np.nanmean(side[pick], 1), [2.5, 97.5])
        return {
            "people": self.people[0],
            "gap": round(float(np.nanmean(side)), 3),
            "low": round(float(low), 3),
            "high": round(float(high), 3),
        }

    def report(self, fewest=5):
        if min(self.people) < fewest:
            return {"people": self.people, "gap": None}
        pick = np.random.default_rng(self.seed).integers(0, self.count, (self.draws, self.count))
        with np.errstate(all="ignore"):
            low, high = np.nanpercentile(self._gap(pick), [2.5, 97.5])
        return {
            "people": self.people,
            "gap": round(float(self._gap(slice(None))), 3),
            "low": round(float(low), 3),
            "high": round(float(high), 3),
        }


def by_archive(rows, values, here, there, keep=None, draws=2000):
    """One contrast in each archive and pooled."""
    keep = np.ones(len(rows), bool) if keep is None else keep
    out = {}
    for name in ARCHIVES + ("both",):
        use = keep if name == "both" else keep & (rows.archive == name)
        out[name] = PersonGap(rows.person[use], values[use], here[use], there[use], draws).report()
    return out


def line(found):
    if found["gap"] is None:
        return f"none n={found['people']}"
    return f"{found['gap']:+.2f} ({found['low']:+.2f} to {found['high']:+.2f}) n={found['people']}"


def show(name, found):
    print(f"  {name}: " + " | ".join(f"{a} {line(found[a])}" for a in ("both",) + ARCHIVES), flush=True)
