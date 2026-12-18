"""Each person's calls in each hexagon they recorded in, as one voice."""

import pickle
import sys
import warnings
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "data" / "experiments" / HERE.name
sys.path.insert(0, str(ROOT / "experiments" / "0330-crow-sound-map"))

from places import Albers, HexGrid, WholeMap  # noqa: E402

from calls import NAMES  # noqa: E402
from drift import region  # noqa: E402

TWINS = 3
PITCH = NAMES.index("pitch")
WEST, EAST = ("California", "Interior West"), ("Midwest", "South", "Northeast")

warnings.filterwarnings("ignore", "Mean of empty slice", RuntimeWarning)


def tile_of(cell):
    return f"{cell[0] // 2}:{cell[1] // 2}"


def side_of(lat, lng):
    name = region(lat, lng)
    return "West" if name in WEST else "East" if name in EAST else name


class Recordings:
    """0326's table of both archives and both halves, kept with the views used here."""

    CACHE = OUT / "recordings.pkl"

    def __init__(self):
        if not self.CACHE.exists():
            OUT.mkdir(parents=True, exist_ok=True)
            self.CACHE.write_bytes(pickle.dumps(self._read()))
        for name, value in pickle.loads(self.CACHE.read_bytes()).items():
            setattr(self, name, value)

    @staticmethod
    def _read():
        from outlines import Outlines

        table, project, grid = WholeMap(), Albers(), HexGrid()
        outlines = Outlines(project)
        raw = table.measures()
        return {
            "ids": np.array([r.id for r in table.rows]),
            "person": table.person,
            "lat": table.lat,
            "lng": table.lng,
            "cell": np.array([grid.cell(*project(a, b)) for a, b in zip(table.lat, table.lng)]),
            "state": np.array([outlines.state_of(a, b) or "" for a, b in zip(table.lat, table.lng)]),
            "raw": raw,
            "calls": table.without_conditions(raw),
            "borrowed": [table.without_conditions(table.borrowed(n)) for n in range(TWINS)],
        }

    def voices(self, measures=None):
        measures = self.calls if measures is None else measures
        return Voices.of(self.person, self.cell, self.lat, self.lng, measures)


@dataclass
class Voices:
    values: np.ndarray
    cell: np.ndarray
    person: np.ndarray
    home: np.ndarray
    lat: np.ndarray
    lng: np.ndarray
    spread: np.ndarray

    @classmethod
    def of(cls, person, cell, lat, lng, measures):
        rows, tiles = defaultdict(list), defaultdict(Counter)
        for i, (who, where) in enumerate(zip(person, map(tuple, cell))):
            rows[who, where].append(i)
            tiles[who][tile_of(where)] += 1
        home = {who: max(sorted(t), key=t.get) for who, t in tiles.items()}
        keys = sorted(rows)
        voices = cls(
            values=np.array([np.nanmean(measures[rows[k]], 0) for k in keys]),
            cell=np.array([where for _, where in keys]),
            person=np.array([who for who, _ in keys]),
            home=np.array([home[who] for who, _ in keys]),
            lat=np.array([lat[rows[k]].mean() for k in keys]),
            lng=np.array([lng[rows[k]].mean() for k in keys]),
            spread=np.ones(measures.shape[1]),
        )
        spread = voices.spread_inside_hexagons()
        return replace(voices, values=voices.values / spread, spread=spread)

    def __len__(self):
        return len(self.values)

    def spread_inside_hexagons(self):
        """How much people differ within one hexagon, measure by measure."""
        _, place = np.unique(self.cell, axis=0, return_inverse=True)
        out = []
        for column in self.values.T:
            have = np.isfinite(column)
            count = np.bincount(place[have], minlength=place.max() + 1)
            mean = np.bincount(place[have], column[have], place.max() + 1) / np.maximum(count, 1)
            inside = ((column[have] - mean[place[have]]) ** 2).sum()
            out.append(np.sqrt(inside / (count[count > 1] - 1).sum()))
        return np.array(out)

    @property
    def tile(self):
        return np.array([tile_of(c) for c in self.cell])

    @property
    def centre(self):
        grid = HexGrid()
        return np.array([grid.centre(tuple(c)) for c in self.cell])

    @property
    def region(self):
        return np.array([region(a, b) for a, b in zip(self.lat, self.lng)])

    @property
    def side(self):
        return np.array([side_of(a, b) for a, b in zip(self.lat, self.lng)])

    def take(self, which):
        return replace(
            self,
            **{k: getattr(self, k)[which] for k in ("values", "cell", "person", "home", "lat", "lng")},
        )

    def with_values(self, values):
        return replace(self, values=values)

    def _by_person(self):
        found = defaultdict(list)
        for i, who in enumerate(self.person):
            found[who].append(i)
        return found

    def drawn_again(self, rng):
        """The same number of people, drawn with replacement."""
        found = list(self._by_person().values())
        picks = rng.integers(0, len(found), len(found))
        return self.take(np.concatenate([found[i] for i in picks]))

    def dealt(self, rng):
        """Whole people swapped among the places of people with as many voices."""
        decks = defaultdict(list)
        for units in self._by_person().values():
            decks[len(units)].append(units)
        loose = [u for size, deck in decks.items() if len(deck) == 1 and size > 1 for u in deck[0]]
        decks = {size: deck for size, deck in decks.items() if len(deck) > 1 or size == 1}
        decks[1] = decks.get(1, []) + [[u] for u in loose]
        values = self.values.copy()
        for deck in decks.values():
            deck = np.array(deck)
            values[deck] = self.values[deck[rng.permutation(len(deck))]]
        return self.with_values(values)

    def shifted(self, where, column, by):
        values = self.values.copy()
        values[where, column] += by
        return self.with_values(values)
