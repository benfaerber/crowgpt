"""The two comparisons, season and time of day, on a person's own recording days."""

from __future__ import annotations

import hashlib

import numpy as np

from almanac import SunDay, aligned_day
from table import MEASURES, NUISANCE, by_day
from within import WithinPerson, holm

BREEDING = (46, 141)
WINTER = (305, 46)
DAWN_HOURS = (-1.0, 1.0)
MIDDAY_MARGIN = 3.0
EVENING_HOURS = (2.0, 1.0)
DAYS_PER_SIDE = 6
DAYS_PER_STAGE = 4


def season_side(row: dict) -> str | None:
    """Breeding up to the first fledglings, or the winter before it. Summer and autumn are left out."""
    day = row["aligned"]
    if BREEDING[0] <= day < BREEDING[1]:
        return "breeding"
    return "winter" if day >= WINTER[0] or day < WINTER[1] else None


def hour_side(row: dict) -> str | None:
    hours = row["after_sunrise"]
    if hours is None:
        return None
    left = SunDay.at(row["day"], row["lat"], row["lng"]).length - hours
    if DAWN_HOURS[0] <= hours <= DAWN_HOURS[1]:
        return "dawn"
    if hours >= MIDDAY_MARGIN and left >= MIDDAY_MARGIN:
        return "day"
    return "evening" if -EVENING_HOURS[1] <= left <= EVENING_HOURS[0] else None


def harmonics(aligned) -> np.ndarray:
    angle = 2 * np.pi * np.asarray(aligned, float) / 365
    return np.stack([np.cos(angle), np.sin(angle), np.cos(2 * angle), np.sin(2 * angle)], axis=1)


def capped(days: list[dict], key, limit: int) -> list[dict]:
    """At most `limit` days per person and cell, picked by a hash, so no one person carries a result."""
    kept = {}
    for d in sorted(days, key=lambda d: hashlib.sha256(f"{d['who']}{d['date']}".encode()).digest()):
        cell = kept.setdefault((d["who"], key(d)), [])
        if len(cell) < limit:
            cell.append(d)
    return [d for cell in kept.values() for d in cell]


def same_place(row: dict) -> str:
    return f"{row['who']}|{round(2 * row['lat'])}|{round(2 * row['lng'])}"


def same_winter(row: dict) -> str:
    """Person and year, with years turning over in July, so each winter is compared with the spring after it."""
    return f"{row['who']}|{row['year'] + (row['day'] > 182)}"


def realigned(rows: list[dict], days_per_degree: float) -> list[dict]:
    return [{**r, "aligned": aligned_day(r["day"], r["lat"], days_per_degree)} for r in rows]


class Units:
    """One unit is the spread between winter recording days of development people."""

    def __init__(self, rows: list[dict], measures=MEASURES):
        days = by_day([r for r in rows if r["half"] == "development" and season_side(r) == "winter"], measures)
        self.scale = {m: float(np.nanstd([d[m] for d in days])) for m in measures}


class Contrast:
    def __init__(self, rows: list[dict], half: str, side, names: tuple[str, str], units: Units,
                 measures=MEASURES, nuisance=NUISANCE, season_terms: bool = False, keep=lambda r: True,
                 block=lambda r: r["who"]):
        labelled = [{**r, "clock": side(r)} for r in rows if half in (r["half"], "all") and keep(r)]
        labelled = [r for r in labelled if r["clock"] in names]
        days = by_day(labelled, tuple(dict.fromkeys((*measures, *nuisance))))
        self.days = capped(days, lambda d: d["clock"], DAYS_PER_SIDE)
        self.flag = np.array([d["clock"] == names[1] for d in self.days], float)
        self.who = np.array([block(d) for d in self.days])
        self.nuisance = np.array([[d[n] for n in nuisance] for d in self.days]).reshape(len(self.days), -1)
        if season_terms:
            self.nuisance = np.c_[self.nuisance, harmonics([d["aligned"] for d in self.days])]
        self.units, self.measures = units, measures

    def fit(self, measure: str, adjusted: bool = True) -> WithinPerson:
        y = np.array([d[measure] for d in self.days]) / self.units.scale[measure]
        return WithinPerson(y, self.flag, self.nuisance if adjusted else np.zeros((len(y), 0)), self.who)

    def table(self, adjusted: bool = True) -> dict:
        out = {m: self.fit(m, adjusted).report() for m in self.measures}
        for m, p in holm({m: r["p"] for m, r in out.items()}).items():
            out[m]["p_holm"] = p
        return out


def season(rows, half, units, **options) -> Contrast:
    return Contrast(rows, half, season_side, ("winter", "breeding"), units, **options)


def hour(rows, half, units, late: bool = False, **options) -> Contrast:
    return Contrast(rows, half, hour_side, ("day", "evening" if late else "dawn"), units, season_terms=True, **options)


class AnnualCurve:
    """Two yearly harmonics fitted on development people, then scored as one column elsewhere."""

    def __init__(self, rows: list[dict], units: Units, measures):
        self.rows, self.units, self.measures = rows, units, measures
        self.shape = {m: self._fit(m) for m in measures}

    def _days(self, half: str, measure: str):
        days = by_day([r for r in self.rows if r["half"] == half], tuple(dict.fromkeys((measure, *NUISANCE))))
        days = capped(days, lambda d: d["stage"], DAYS_PER_STAGE)
        y = np.array([d[measure] for d in days]) / self.units.scale[measure]
        others = np.array([[d[n] for n in NUISANCE if n != measure] for d in days])
        return y, harmonics([d["aligned"] for d in days]), others, np.array([d["who"] for d in days])

    def _fit(self, measure: str) -> np.ndarray:
        y, wave, others, who = self._days("development", measure)
        model = WithinPerson(y, wave[:, 0], np.c_[wave[:, 1:], others], who)
        return model.coefficients()[:4]

    def height(self, measure: str) -> tuple[float, int, int]:
        curve = harmonics(np.arange(1, 366)) @ self.shape[measure]
        return float(np.ptp(curve)), int(curve.argmax() + 1), int(curve.argmin() + 1)

    def score(self, half: str) -> dict:
        out = {}
        for m in self.measures:
            y, wave, others, who = self._days(half, m)
            out[m] = WithinPerson(y, wave @ self.shape[m], others, who).report()
        for m, p in holm({m: r["p"] for m, r in out.items()}).items():
            out[m]["p_holm"] = p
        return out
