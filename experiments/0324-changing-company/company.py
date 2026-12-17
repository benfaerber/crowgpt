"""Call sequences of identified captive crows, joined to the company they were kept in."""

import csv
import hashlib
import os
import re
from dataclasses import dataclass, replace
from datetime import date, datetime
from functools import cached_property
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data"))
SOURCE = DATA / "experiments" / "0256-independent-sequences"
HASH = {
    "sequences.csv": "1767a98b5dbe672ed7f73edb37bab6a03e868929706b59e472b140ebd1a84807",
    "demographics.csv": "106ac824f754b22c039ebae76db1af35341de20207e2376928e7384683f3b17c",
}

CAGES = {
    "HL": ("alicante", "greeno", "greenz", "white"),
    "HR": ("ibiza", "martinez", "valencia", "xufa"),
    "VL": ("cabezon", "pobla"),
    "VR": (
        "bluepoint",
        "bluestripes",
        "redcross",
        "redpoint",
        "redstripes",
        "whitecross",
        "whitepoint",
        "whitestripes",
    ),
    "KG": ("gabi", "hugo", "klaus", "resa"),
    "BP": ("baerchen", "peter"),
    "FT": ("franz", "toeffel"),
    "RO": ("olaf", "ruediger"),
    "WG": ("gertrude", "walter"),
    "MW": ("munin", "willi"),
    "NI": ("nino",),
}
CAGE_OF = {bird: cage for cage, birds in CAGES.items() for bird in birds}
MEASURES = ("count", "duration", "spacing")
SPAIN = ("HL", "HR", "VL", "VR")
ROUTINE = re.compile(r"\d(bf|af|pf|am|pm|am:bf|am:af)?$")


def read(name):
    raw = (SOURCE / name).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == HASH[name]
    rows = csv.DictReader(raw.decode("utf8").splitlines())
    return [{k.strip(): v.strip() for k, v in r.items()} for r in rows]


def grouped(items, key):
    out = {}
    for item in items:
        out.setdefault(key(item), []).append(item)
    return out


@dataclass(frozen=True)
class Company:
    label: str
    size: int


@dataclass(frozen=True)
class Sequence:
    bird: str
    company: Company
    day: date
    file: str
    length: int
    on: np.ndarray
    off: np.ndarray
    issues: tuple

    @property
    def cage(self):
        return CAGE_OF[self.bird]

    @property
    def routine(self):
        return self.cage not in SPAIN or bool(ROUTINE.search(self.file))

    @cached_property
    def values(self):
        starts = np.diff(self.on)
        return {
            "count": np.log(self.length),
            "duration": np.mean(np.log(self.off - self.on)),
            "spacing": np.mean(np.log(starts))
            if len(starts) and starts.min() > 0
            else np.nan,
        }


class SequenceReader:
    """Rows of one sequence, checked by the rules of 0256."""

    def __init__(self, rows):
        self.rows = sorted(rows, key=lambda r: float(r["onset"]))
        self.on = np.array([round(float(r["onset"]) * 1e6) for r in self.rows]) / 1e6
        self.off = np.array([round(float(r["offset"]) * 1e6) for r in self.rows]) / 1e6

    def _varies(self, *fields):
        return any(len({r[f] for r in self.rows}) > 1 for f in fields)

    def issues(self):
        rows, width, gap = self.rows, self.off - self.on, self.on[1:] - self.off[:-1]
        checks = {
            "count": self._varies("length") or len(rows) != int(rows[0]["length"]),
            "incomplete": any(r["sequence_complete"] != "y" for r in rows),
            "warning": any(r["comment"] or r["correction"] for r in rows),
            "ambiguous": self._varies("date", "Group", "Groupsize", "Population"),
            "duration": bool(np.any((width < 0.0599999) | (width > 2.0000001))),
            "overlap": bool(np.any(gap < -1e-9)),
            "pause": bool(np.any(gap > 1.0000001)),
        }
        return tuple(k for k, bad in checks.items() if bad)

    def sequence(self):
        r = self.rows[0]
        return Sequence(
            r["individual"],
            Company(r["Group"], int(r["Groupsize"])),
            datetime.strptime(r["date"], "%d.%m.%y").date(),
            r["filename"],
            int(r["length"]),
            self.on,
            self.off,
            self.issues(),
        )


class FileDate:
    """The date written in a file name, where there is one."""

    FULL = re.compile(r"(20\d\d)(\d\d)(\d\d)")
    DOTTED = re.compile(r"(\d{1,2})\.(\d{1,2})\.(20\d\d)")
    DAY_MONTH = re.compile(r"(\d\d)\.(\d\d)\. ")
    TOLERANCE = 3

    def __init__(self, name, typed):
        self.typed = typed
        self.day = self._read(name, typed)

    def _read(self, name, typed):
        if m := self.FULL.search(name):
            y, mo, d = map(int, m.groups())
        elif m := self.DOTTED.search(name):
            d, mo, y = map(int, m.groups())
        elif m := self.DAY_MONTH.search(name):
            d, mo, y = int(m[1]), int(m[2]), typed.year
        else:
            return None
        try:
            return date(y, mo, d)
        except ValueError:
            return None

    @property
    def disputed(self):
        return (
            self.day is not None and abs((self.day - self.typed).days) > self.TOLERANCE
        )


class Table:
    """All sequences, with views for each exclusion rule."""

    def __init__(self, sequences):
        self.sequences = sequences

    @classmethod
    def load(cls):
        rows = grouped(
            read("sequences.csv"),
            lambda r: (r["filename"], r["individual"], int(r["sequence_id"])),
        )
        found = [SequenceReader(v).sequence() for v in rows.values()]
        return cls(cls._mark_conflicts(found))

    @staticmethod
    def _mark_conflicts(found):
        """A bird cannot be inside two of its own sequences at once."""
        bad = set()
        for same in grouped(found, lambda s: (s.file, s.bird)).values():
            same = sorted(same, key=lambda s: s.on[0])
            for i, s in enumerate(same):
                for t in same[i + 1 :]:
                    if t.on[0] >= s.off[-1]:
                        break
                    bad |= {id(s), id(t)}
        return [
            replace(s, issues=(*s.issues, "own_conflict")) if id(s) in bad else s
            for s in found
        ]

    def where(self, keep):
        return Table([s for s in self.sequences if keep(s)])

    def clean(self):
        return self.where(lambda s: not s.issues)

    def undisputed(self):
        return self.where(lambda s: not FileDate(s.file, s.day).disputed)

    def routine(self):
        return self.where(lambda s: s.routine)

    def redated(self):
        return Table([self._redate(s) for s in self.sequences])

    @staticmethod
    def _redate(s):
        stamp = FileDate(s.file, s.day)
        if not stamp.disputed or not 2010 <= stamp.day.year <= 2015:
            return s
        return replace(
            s, day=stamp.day, company=History.company(s.bird, stamp.day, s.company)
        )

    def merged(self, pause=2.0):
        """Join a bird's neighbouring sequences when the silence between them is short."""
        out = []
        for group in grouped(
            self.sequences, lambda s: (s.file, s.bird, s.day, s.company)
        ).values():
            run = []
            for s in sorted(group, key=lambda s: s.on[0]):
                if run and s.on[0] - run[-1].off[-1] < pause:
                    last = run.pop()
                    s = replace(
                        last,
                        length=last.length + s.length,
                        on=np.concatenate([last.on, s.on]),
                        off=np.concatenate([last.off, s.off]),
                    )
                run.append(s)
            out += run
        return Table(out)

    def daily(self, measure):
        """Mean of one measure for each bird, company and day."""
        cells = {}
        for s in self.sequences:
            v = s.values[measure]
            if np.isfinite(v):
                cells.setdefault((s.bird, s.company, s.day), []).append(v)
        return {k: float(np.mean(v)) for k, v in cells.items()}


class History:
    """Company by date in the two cages that changed, for files with a mistyped date."""

    STEPS = {
        "HL": [
            (date(2013, 4, 30), Company("HL", 4)),
            (date(2013, 12, 31), Company("HL3", 3)),
        ],
        "HR": [(date(2013, 6, 20), Company("HR", 2)), (date.max, Company("HR4", 4))],
    }
    PAIRS = {
        "greeno": Company("GreenOWhiteStripes", 2),
        "greenz": Company("GreenZ&White", 2),
        "white": Company("GreenZ&White", 2),
    }

    @classmethod
    def company(cls, bird, day, typed):
        for last, company in cls.STEPS.get(CAGE_OF[bird], []):
            if day <= last:
                return company
        return cls.PAIRS.get(bird, typed)


@dataclass(frozen=True)
class Period:
    first: date
    last: date
    companies: tuple

    def __contains__(self, key):
        _, company, day = key
        return self.first <= day <= self.last and company in self.companies


@dataclass(frozen=True)
class Arm:
    """One cage over one calendar comparison."""

    cage: str
    before: Period
    after: Period

    def birds(self, daily, least=3):
        out = {}
        for bird in CAGES[self.cage]:
            sides = [
                [v for k, v in sorted(daily.items(), key=str) if k[0] == bird and k in p]
                for p in (self.before, self.after)
            ]
            if min(map(len, sides)) >= least:
                out[bird] = sides
        return out

    def change(self, daily, least=3):
        birds = self.birds(daily, least)
        if not birds:
            return np.nan
        return float(np.mean([np.mean(b) - np.mean(a) for a, b in birds.values()]))


@dataclass(frozen=True)
class Regrouping:
    """A cage whose company changed, beside cages that kept theirs over the same weeks."""

    name: str
    moved: Arm
    stayed: tuple

    @property
    def arms(self):
        return (self.moved, *self.stayed)

    @property
    def toward_larger(self):
        small, large = (p.companies[0].size for p in (self.moved.before, self.moved.after))
        return np.sign(large - small)


def arm(cage, first, split, last, before, after=None, resume=None):
    before = tuple(Company(*c) for c in before)
    after = tuple(Company(*c) for c in after) if after else before
    return Arm(
        cage,
        Period(first, split, before),
        Period(resume or date.fromordinal(split.toordinal() + 1), last, after),
    )


def regroupings():
    spring = date(2012, 12, 27), date(2013, 4, 30), date(2013, 9, 30)
    winter = date(2013, 5, 1), date(2013, 9, 30), date(2014, 4, 30)
    fledge = date(2012, 12, 27), date(2013, 6, 20), date(2014, 4, 30)
    hugo = date(2010, 4, 1), date(2010, 12, 31), date(2012, 9, 30)
    vl, vr = [("VL", 2)], [("VR", 7)]
    return [
        Regrouping(
            "HL four to three",
            arm("HL", *spring, [("HL", 4)], [("HL3", 3)]),
            (arm("VL", *spring, vl), arm("VR", *spring, vr)),
        ),
        Regrouping(
            "HL three to pairs",
            arm(
                "HL",
                *winter,
                [("HL3", 3)],
                [("GreenZ&White", 2), ("GreenOWhiteStripes", 2)],
            ),
            (arm("HR", *winter, [("HR4", 4)]), arm("VL", *winter, vl)),
        ),
        Regrouping(
            "HR pair to four",
            arm("HR", *fledge, [("HR", 2)], [("HR4", 4)]),
            (arm("VL", *fledge, vl), arm("VR", *fledge, vr)),
        ),
        Regrouping(
            "KG four to three",
            arm("KG", *hugo, [("HugoKlausGabiResa", 4)], [("KlausGabiResa", 3)]),
            (
                arm("BP", *hugo, [("BaerchenPeter", 2)]),
                arm("FT", *hugo, [("FranzToeffel", 2)]),
                arm("RO", *hugo, [("RuedigerOlaf", 2)]),
            ),
        ),
    ]


def season_matched():
    """January to April in consecutive years, so that season cannot differ."""
    span = {"first": date(2013, 1, 1), "split": date(2013, 4, 30), "last": date(2014, 4, 30)}
    resume = date(2014, 1, 1)
    vl = arm("VL", **span, before=[("VL", 2)], resume=resume)
    return [
        Regrouping(
            "HL four to pair, same months",
            arm("HL", **span, before=[("HL", 4)], after=[("GreenZ&White", 2)], resume=resume),
            (vl,),
        ),
        Regrouping(
            "HR pair to four, same months",
            arm("HR", **span, before=[("HR", 2)], after=[("HR4", 4)], resume=resume),
            (vl,),
        ),
    ]
