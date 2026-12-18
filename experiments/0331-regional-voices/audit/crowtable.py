"""The audit's own reading of the recordings: database rows, people, places and cached measures.

Shares no code with 0331 or the experiments it imports. Common ground is the
database, the cached measurement files and the definitions being audited (the
hand-drawn line, the projection and the hexagon size).
"""

import datetime
import json
import pickle
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

FOLDER = Path(__file__).resolve().parents[1]
ROOT = FOLDER.parents[1]
DATA = ROOT / "data"
MEASURED = DATA / "experiments" / "0326-do-neighbours-sound-alike"
SCRATCH = DATA / "experiments" / FOLDER.name / "audit"
MEASURES = ["duration", "peak_position", "pitch", "pitch_rise", "pitch_fall", "harmonic_contrast", "onset_spacing"]
PITCH = MEASURES.index("pitch")
OUTSIDE = "C"
WEST = ("California", "Interior West")
EAST = ("Midwest", "South", "Northeast")


def km(lat, lng, lats, lngs):
    a, b = np.radians(lat), np.radians(np.asarray(lats, float))
    turn = np.radians(np.asarray(lngs, float) - lng)
    inner = np.sin(a) * np.sin(b) + np.cos(a) * np.cos(b) * np.cos(turn)
    return 6371.0 * np.arccos(np.clip(inner, -1, 1))


def flat(name):
    text = re.sub(r"[\W_]", "", unicodedata.normalize("NFKC", name or "").casefold())
    return "" if text in ("unknown", "anonymous", "anon") else text


def hand_drawn_region(lat, lng):
    """0326's six regions, written out again from its definition."""
    if lng < -120 and lat < 42:
        return "California"
    if lng < -114.5 and lat < 36:
        return "California"
    if lng < -121:
        return "Pacific Northwest"
    if lng < -102:
        return "Interior West"
    if lat < 37:
        return "South"
    return "Midwest" if lng < -83 else "Northeast"


def side(region):
    return "West" if region in WEST else "East" if region in EAST else region


def cached(kind):
    out = {}
    for path in sorted((MEASURED / kind).glob("*.pkl")):
        for row in pickle.loads(path.read_bytes()):
            out[row["id"]] = row
    return out


class Projection:
    """Albers equal-area cone for North America, in kilometres from 38N 96W."""

    EARTH = 6371.0

    def __init__(self, first=29.5, second=45.5, lat=38.0, lng=-96.0):
        one, two = np.radians(first), np.radians(second)
        self.cone = (np.sin(one) + np.sin(two)) / 2
        self.constant = np.cos(one) ** 2 + 2 * self.cone * np.sin(one)
        self.middle = lng
        self.zero = self._rho(lat)

    def _rho(self, lat):
        return self.EARTH * np.sqrt(self.constant - 2 * self.cone * np.sin(np.radians(lat))) / self.cone

    def xy(self, lat, lng):
        rho = self._rho(np.asarray(lat, float))
        theta = self.cone * np.radians(np.asarray(lng, float) - self.middle)
        return rho * np.sin(theta), self.zero - rho * np.cos(theta)


class Hexagons:
    """Pointy-topped hexagons in axial coordinates, by cube rounding."""

    def __init__(self, size=105.0):
        self.size = size

    def cells(self, x, y):
        q = (x * np.sqrt(3) / 3 - y / 3) / self.size
        r = (2 * y / 3) / self.size
        cube = np.stack([q, -q - r, r], 1)
        whole = np.round(cube)
        off = np.abs(whole - cube)
        worst = off.argmax(1)
        rows = np.arange(len(cube))
        whole[rows, worst] = -(whole.sum(1) - whole[rows, worst])
        return whole[:, [0, 2]].astype(int)

    def centres(self, cells):
        cells = np.asarray(cells, float)
        return np.stack([self.size * np.sqrt(3) * (cells[:, 0] + cells[:, 1] / 2), self.size * 1.5 * cells[:, 1]], 1)

    @staticmethod
    def steps(a, b):
        dq, dr = a[..., 0] - b[..., 0], a[..., 1] - b[..., 1]
        return (np.abs(dq) + np.abs(dr) + np.abs(dq + dr)) // 2


class Union:
    def __init__(self):
        self.up = {}

    def root(self, item):
        path = []
        while self.up.setdefault(item, item) != item:
            path.append(item)
            item = self.up[item]
        for step in path:
            self.up[step] = item
        return item

    def join(self, a, b):
        self.up[self.root(a)] = self.root(b)


class Rows:
    """Every located, dated, named American Crow recording of the three archives."""

    FORMATS = {"mpga": "mp3", "3gp": "m4a"}

    def __init__(self):
        settings = json.loads((MEASURED / "archives.json").read_text())
        self.letters = settings["letters"]
        self.details = self._details(DATA / settings["details"])
        self.rows = self._read()

    @staticmethod
    def _details(path):
        out = {}
        for line in path.open():
            row = json.loads(line)
            out[str(row["id"])] = row
        return out

    def _read(self):
        db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        marks = ",".join("?" * len(self.letters))
        query = f"""select id, source, source_ref, file_path, lat, lng, date, raw, recordist, recordist_id,
                    location, quality, length from recordings
                    where slug = 'american-crow' and downloaded = 1 and source in ({marks}) order by id"""
        out = []
        for rid, source, ref, path, lat, lng, date, raw, who, who_id, place, quality, length in db.execute(
            query, list(self.letters)
        ):
            letter = self.letters[source]
            raw = json.loads(raw or "{}")
            names, stamp = [who], ""
            if letter == "A":
                stamp = (raw.get("obsDt") or "")[11:16] if raw.get("obsTime") is not None else ""
            elif letter == "B":
                detail = self.details.get(ref.split("/")[0])
                if detail is None or detail.get("obscured") or detail.get("geoprivacy"):
                    continue
                if detail.get("positional_accuracy") is None or detail["positional_accuracy"] > 2000:
                    continue
                user = detail.get("user") or {}
                names += [user.get("name"), user.get("login")]
                stamp = (detail.get("time_observed_at") or "")[11:16]
            else:
                lng = float(raw["lon"]) if raw.get("lon") else None
                stamp = raw.get("time") or ""
            if lat is None or lng is None or not (24 < lat < 72 and -170 < lng < -50):
                continue
            try:
                day = datetime.date.fromisoformat((date or "")[:10])
            except ValueError:
                continue
            names = sorted({flat(n) for n in names} - {""})
            if day.year < 1950 or not names:
                continue
            clock = re.fullmatch(r"(\d{1,2}):(\d{2})", stamp)
            suffix = Path(path).suffix.lower().lstrip(".")
            out.append(
                {
                    "id": rid,
                    "archive": letter,
                    "ref": ref,
                    "lat": float(lat),
                    "lng": float(lng),
                    "day": day,
                    "hour": int(clock[1]) + int(clock[2]) / 60 if clock else None,
                    "names": names,
                    "shown": who or "",
                    "account": f"{source}:{who_id or names[0]}",
                    "format": self.FORMATS.get(suffix, suffix),
                    "place": place or "",
                    "quality": quality or "",
                    "raw": raw,
                }
            )
        db.close()
        return out


class People:
    """Accounts joined into people: by shared name, and by turning up together."""

    def __init__(self, rows, shared_days=2, lookalikes=False, within_km=1.0):
        self.rows = rows
        self.union = Union()
        for r in rows:
            for name in r["names"]:
                self.union.join(r["account"], "name:" + name)
        self.met = self._meetings(within_km)
        for (a, b), days in self.met.items():
            if len(days) >= shared_days:
                self.union.join(a, b)
        self.lookalike_joins = self._lookalikes() if lookalikes else 0
        label = {}
        self.of = {}
        for r in rows:
            root = self.union.root(r["account"])
            self.of[r["id"]] = label.setdefault(root, f"p{len(label):05d}")

    def _meetings(self, within_km):
        by_day = defaultdict(list)
        for r in self.rows:
            by_day[r["day"]].append(r)
        met = defaultdict(set)
        for day, group in by_day.items():
            lat = np.array([g["lat"] for g in group])
            lng = np.array([g["lng"] for g in group])
            for i, r in enumerate(group):
                for j in np.flatnonzero(km(r["lat"], r["lng"], lat, lng) < within_km):
                    if group[j]["account"] > r["account"]:
                        met[r["account"], group[j]["account"]].add(day)
        return met

    def _lookalikes(self):
        """Accounts within about 25 km whose names contain one another, or share a surname and initial."""
        cells = defaultdict(set)
        for r in self.rows:
            for name in r["names"]:
                if len(name) >= 5:
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            cells[round(r["lat"] * 4) + dx, round(r["lng"] * 3) + dy].add((name, r["account"]))
        joins = 0
        for group in cells.values():
            group = sorted(group)
            for i, (name, account) in enumerate(group):
                for other, theirs in group[i + 1 :]:
                    if account == theirs or self.union.root(account) == self.union.root(theirs):
                        continue
                    short, long = sorted((name, other), key=len)
                    alike = short in long or (short[-6:] == long[-6:] and short[0] == long[0])
                    if alike:
                        self.union.join(account, theirs)
                        joins += 1
        return joins


class Conditions:
    """What the recording conditions alone predict, taken out with other people's recordings."""

    def __init__(self, rows, items, traces, person, penalty=300.0, folds=10, seed=0):
        self.archive = np.array([r["archive"] for r in rows])
        self.person = np.asarray(person)
        self.penalty, self.folds = penalty, folds
        self.x = self._design(rows, items, traces)
        people = np.unique(self.person)
        deal = dict(zip(people, np.random.default_rng(seed).permutation(len(people)) % folds))
        self.fold = np.array([deal[p] for p in self.person])

    @staticmethod
    def _design(rows, items, traces):
        bed = np.array([i["bed"] for i in items], float)
        bed = np.where(np.isnan(bed), np.nanmean(bed, 0), bed)
        snr = np.array([i["snr"] for i in items], float)
        floor = np.array([np.percentile(traces[r["id"]], 20) for r in rows], float)
        year = np.array([r["day"].timetuple().tm_yday for r in rows]) / 365.25 * 2 * np.pi
        hour = np.array([np.nan if r["hour"] is None else r["hour"] for r in rows]) / 24 * 2 * np.pi
        known = ~np.isnan(hour)
        kind = np.array([r["format"] for r in rows])
        level = np.column_stack([bed - bed.mean(1, keepdims=True), floor, snr])
        return np.column_stack(
            [
                level,
                level**2,
                np.sin(year),
                np.cos(year),
                np.sin(2 * year),
                np.cos(2 * year),
                known,
                np.where(known, np.sin(hour), 0),
                np.where(known, np.cos(hour), 0),
                *[kind == f for f in ("mp3", "m4a", "wav")],
            ]
        ).astype(float)

    def removed(self, values):
        out = np.full(values.shape, np.nan)
        for archive in np.unique(self.archive):
            mine = np.flatnonzero(self.archive == archive)
            x = self.x[mine]
            x = (x - x.mean(0)) / (x.std(0) + 1e-9)
            for column in range(values.shape[1]):
                y = values[mine, column]
                have = np.isfinite(y)
                for fold in range(self.folds):
                    train = have & (self.fold[mine] != fold)
                    test = have & (self.fold[mine] == fold)
                    if not test.any():
                        continue
                    centre, level = x[train].mean(0), y[train].mean()
                    a = x[train] - centre
                    weights = np.linalg.solve(a.T @ a + self.penalty * np.eye(a.shape[1]), a.T @ (y[train] - level))
                    out[mine[test], column] = y[test] - level - (x[test] - centre) @ weights
        return out


class MainTable:
    """Measured recordings of the two main archives, one row each, with exact copies dropped."""

    def __init__(self, shared_days=2, lookalikes=False, within_km=1.0, seed=0, source=None):
        source = source or Rows()
        self.all_rows = source.rows
        self.people = People(source.rows, shared_days, lookalikes, within_km)
        parts, done = cached("parts"), cached("measured")
        done = {i: m for i, m in done.items() if not m["refused"]}
        rows, seen = [], set()
        for r in source.rows:
            if r["archive"] == OUTSIDE or r["id"] not in done:
                continue
            sha = parts[r["id"]]["sha"]
            if sha in seen:
                continue
            seen.add(sha)
            rows.append(r)
        self.parts = parts
        self.rows = rows
        self.items = [done[r["id"]] for r in rows]
        self.measured, self.kept = self.items, np.arange(len(rows))
        self.ids = np.array([r["id"] for r in rows])
        self.person = np.array([self.people.of[r["id"]] for r in rows])
        self.archive = np.array([r["archive"] for r in rows])
        self.lat = np.array([r["lat"] for r in rows])
        self.lng = np.array([r["lng"] for r in rows])
        self.day = np.array([r["day"].toordinal() for r in rows])
        with np.errstate(all="ignore"):
            self.raw = np.array([np.nanmedian(i["measures"], 0) for i in self.items])
        self.conditions = Conditions(rows, self.items, {r["id"]: parts[r["id"]]["trace"] for r in rows}, self.person, seed=seed)
        self.clean = self.conditions.removed(self.raw)
        self.region = np.array([hand_drawn_region(a, b) for a, b in zip(self.lat, self.lng)])
        projection, grid = Projection(), Hexagons()
        self.cell = grid.cells(*projection.xy(self.lat, self.lng))

    def keep(self, which):
        """The same table with only some rows, for dropping copies found another way."""
        for name in ("ids", "person", "archive", "lat", "lng", "day", "raw", "clean", "region", "cell"):
            setattr(self, name, getattr(self, name)[which])
        self.rows = [r for r, k in zip(self.rows, which) if k]
        self.items = [i for i, k in zip(self.items, which) if k]
        self.kept = self.kept[which]
        return self

    def borrowed(self, n):
        blank = np.full(len(MEASURES), np.nan)
        with np.errstate(all="ignore"):
            raw = np.array(
                [np.nanmedian(i["twins"][n]["measures"], 0) if len(i["twins"]) > n else blank for i in self.measured]
            )
        return self.conditions.removed(raw)[self.kept]


def person_counts(person):
    return Counter(person)
