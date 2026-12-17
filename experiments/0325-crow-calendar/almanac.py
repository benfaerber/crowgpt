"""Sun times and the breeding calendar, from a date and a place alone."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np
from scipy.spatial import cKDTree

REFERENCE_LATITUDE = 42.0
DAYS_PER_DEGREE = 3.0
STAGES = {
    "winter": (305, 45),
    "pre_laying": (46, 95),
    "eggs_and_nestlings": (96, 156),
    "dependent_young": (157, 227),
    "autumn": (228, 304),
}


@dataclass(frozen=True)
class SunDay:
    """Sunrise and sunset in UTC hours for one date and place (NOAA approximation)."""

    sunrise: float
    sunset: float

    @classmethod
    def at(cls, day_of_year: int, latitude: float, longitude: float) -> "SunDay | None":
        angle = 2 * math.pi / 365 * (day_of_year - 1)
        equation = 229.18 * (0.000075 + 0.001868 * math.cos(angle) - 0.032077 * math.sin(angle)
                             - 0.014615 * math.cos(2 * angle) - 0.040849 * math.sin(2 * angle))
        tilt = (0.006918 - 0.399912 * math.cos(angle) + 0.070257 * math.sin(angle)
                - 0.006758 * math.cos(2 * angle) + 0.000907 * math.sin(2 * angle)
                - 0.002697 * math.cos(3 * angle) + 0.00148 * math.sin(3 * angle))
        lat = math.radians(latitude)
        cosine = (math.cos(math.radians(90.833)) / (math.cos(lat) * math.cos(tilt))
                  - math.tan(lat) * math.tan(tilt))
        if not -1 < cosine < 1:
            return None
        half_day = math.degrees(math.acos(cosine))
        noon = (720 - 4 * longitude - equation) / 60
        return cls(noon - half_day / 15, noon + half_day / 15)

    @property
    def length(self) -> float:
        return self.sunset - self.sunrise

    def phase(self, utc_hour: float) -> float:
        """0 at sunrise, 1 at sunset, wrapped so solar midnight is the seam."""
        noon = (self.sunrise + self.sunset) / 2
        offset = (utc_hour - noon + 12) % 24 - 12
        return 0.5 + offset / self.length

    def hours_after_sunrise(self, utc_hour: float) -> float:
        return self.phase(utc_hour) * self.length


class Zones:
    """Time zone of a point, borrowed from the nearest of several thousand located observations."""

    def __init__(self, places: np.ndarray, names: list[str]):
        self.names = names
        self.tree = cKDTree(self._scaled(places))

    @staticmethod
    def _scaled(places) -> np.ndarray:
        places = np.atleast_2d(np.asarray(places, float))
        return np.c_[places[:, 0], places[:, 1] * np.cos(np.radians(places[:, 0]))]

    def name(self, latitude: float, longitude: float) -> str:
        _, neighbours = self.tree.query(self._scaled([latitude, longitude])[0], k=5)
        votes = [self.names[i] for i in neighbours]
        return max(votes, key=lambda v: (votes.count(v), -votes.index(v)))

    def utc_hour(self, local: datetime, latitude: float, longitude: float) -> float:
        zoned = local.replace(tzinfo=ZoneInfo(self.name(latitude, longitude)))
        moment = zoned.astimezone(timezone.utc)
        return moment.hour + moment.minute / 60


def aligned_day(day_of_year: int, latitude: float, days_per_degree: float = DAYS_PER_DEGREE) -> float:
    """Day of year shifted so the breeding calendar matches that at 42 degrees north."""
    return (day_of_year - days_per_degree * (latitude - REFERENCE_LATITUDE) - 1) % 365 + 1


def stage(day: float) -> str:
    for name, (first, last) in STAGES.items():
        inside = first <= day < last + 1 if first < last else day >= first or day < last + 1
        if inside:
            return name
    raise ValueError(day)
