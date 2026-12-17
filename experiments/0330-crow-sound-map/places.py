"""Average the calls measured in 0326 over people, then over hexagons of the map."""

import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data" / "experiments" / HERE.name
sys.path.insert(0, str(ROOT / "experiments" / "0326-do-neighbours-sound-alike"))

from calls import FPS, NAMES
from drift import region
from table import Table, block_of

HEX_KM = 105
FEWEST_PEOPLE = 3


class WholeMap(Table):
    """0326's table without its split, since nothing is tested here."""

    def __init__(self):
        super().__init__(half=None)

    def _at_home(self, rows, half):
        tally = defaultdict(lambda: defaultdict(int))
        for r in rows:
            tally[r.person][block_of(r.lat, r.lng)] += 1
        self.home = {p: max(sorted(t), key=t.get) for p, t in tally.items()}
        return rows


class Albers:
    """Equal-area projection of North America, in kilometres."""

    RADIUS = 6371.0

    def __init__(self, south=29.5, north=45.5, lat=38.0, lng=-96.0):
        a, b, c = np.radians([south, north, lat])
        self.n = (np.sin(a) + np.sin(b)) / 2
        self.c = np.cos(a) ** 2 + 2 * self.n * np.sin(a)
        self.lng = np.radians(lng)
        self.origin = self._radius(c)

    def _radius(self, lat):
        return self.RADIUS * np.sqrt(self.c - 2 * self.n * np.sin(lat)) / self.n

    def __call__(self, lat, lng):
        radius = self._radius(np.radians(lat))
        angle = self.n * (np.radians(lng) - self.lng)
        return radius * np.sin(angle), self.origin - radius * np.cos(angle)


class HexGrid:
    """Pointy-topped hexagons, named by axial coordinates."""

    def __init__(self, size=HEX_KM):
        self.size = size

    def cell(self, x, y):
        q = (np.sqrt(3) / 3 * x - y / 3) / self.size
        r = 2 / 3 * y / self.size
        s = -q - r
        rq, rr, rs = np.round(q), np.round(r), np.round(s)
        dq, dr, ds = abs(rq - q), abs(rr - r), abs(rs - s)
        if dq > dr and dq > ds:
            rq = -rr - rs
        elif dr > ds:
            rr = -rq - rs
        return int(rq), int(rr)

    def centre(self, cell):
        q, r = cell
        return self.size * np.sqrt(3) * (q + r / 2), self.size * 1.5 * r


@dataclass(frozen=True)
class Measure:
    key: str
    column: int

    def natural(self, value):
        """From the additive scale 0326 measured on to a unit people use."""
        if self.key == "pitch":
            return 440 * 2 ** (value / 12)
        if self.key in ("duration", "onset_spacing"):
            return 1000 * 2**value / FPS
        return value


MEASURES = [
    Measure(k, NAMES.index(k))
    for k in ("pitch", "harmonic_contrast", "duration", "onset_spacing")
]


class Pooled:
    """Place averages, pulled toward the overall one where few people recorded."""

    def __init__(self, groups):
        self.groups = {k: np.asarray(v) for k, v in groups.items() if len(v) >= FEWEST_PEOPLE}
        count = np.array([len(v) for v in self.groups.values()])
        mean = np.array([v.mean() for v in self.groups.values()])
        within = sum(((v - v.mean()) ** 2).sum() for v in self.groups.values())
        self.person_variance = within / (count.sum() - len(count))
        weight = count / self.person_variance
        centre = (weight * mean).sum() / weight.sum()
        spread = (weight * (mean - centre) ** 2).sum() - (len(count) - 1)
        scale = weight.sum() - (weight**2).sum() / weight.sum()
        self.place_variance = max(0.0, spread / scale)
        weight = 1 / (self.place_variance + self.person_variance / count)
        self.centre = float((weight * mean).sum() / weight.sum())

    @property
    def person_sd(self):
        return float(np.sqrt(self.person_variance))

    def estimate(self, key):
        values = self.groups[key]
        noise = self.person_variance / len(values)
        trust = self.place_variance / (self.place_variance + noise)
        return (
            float(self.centre + trust * (values.mean() - self.centre)),
            float(np.sqrt(trust * noise)),
        )


class Places:
    def __init__(self):
        self.table = table = WholeMap()
        raw = table.measures()
        self.clean = table.without_conditions(raw) + np.nanmean(raw, 0)
        self.crow = table.crow_scores()
        self.snr = np.array([m["snr"] for m in table.items])
        self.project, self.grid = Albers(), HexGrid()
        self.cells = [
            self.grid.cell(*self.project(a, b)) for a, b in zip(table.lat, table.lng)
        ]
        self.regions = [region(a, b) for a, b in zip(table.lat, table.lng)]

    def people(self, keys, column):
        """One value per person in each place."""
        seen = defaultdict(lambda: defaultdict(list))
        for i, key in enumerate(keys):
            value = self.clean[i, column]
            if not np.isnan(value):
                seen[key][self.table.person[i]].append(value)
        return {k: [np.mean(v) for v in who.values()] for k, who in seen.items()}

    def pooled(self, keys):
        return {m.key: Pooled(self.people(keys, m.column)) for m in MEASURES}
