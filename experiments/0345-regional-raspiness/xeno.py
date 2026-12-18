"""Test 6: people found only in Xeno-canto, as measured, against the map drawn from the two archives."""

import numpy as np
from callmap import NAMES, REACH_KM, HexGrid  # isort: skip

from hexvoices import EAST, WEST, Albers, region
from measure import MEASURED, stored
from outside import Outsiders
from rivals import Smooth

DRAWS = 4000


class XenoCanto:
    def __init__(self, recordings):
        self.recordings, self.outsiders = recordings, Outsiders()
        self.done = stored(MEASURED)
        project, grid = Albers(), HexGrid()
        o = self.outsiders
        self.centres = np.array([grid.centre(grid.cell(*project(a, b))) for a, b in zip(o.lat, o.lng)])
        self.people, self.who = np.unique(o.person, return_inverse=True)
        side = np.array([region(a, b) for a, b in zip(o.lat, o.lng)])
        self.west, self.east = np.isin(side, WEST), np.isin(side, EAST)

    def _per_person(self, values, mask=None):
        mask = np.ones(len(values), bool) if mask is None else mask
        seen = np.bincount(self.who[mask], minlength=len(self.people))
        total = np.bincount(self.who[mask], values[mask], len(self.people))
        return np.where(seen > 0, total / np.maximum(seen, 1), np.nan)

    def report(self, name):
        column = NAMES.index(name)
        raw = np.array([np.nanmedian(self.done[r.id]["measures"], 0)[column] for r in self.outsiders.rows])
        drawn = Smooth(self.recordings.voices_of(self.recordings.measure(name)))
        mine, expected = self._per_person(raw), self._per_person(drawn.predict(self.centres, REACH_KM)[:, 0])
        west, east = self._per_person(raw, self.west), self._per_person(raw, self.east)
        pick = np.random.default_rng(345).integers(0, len(mine), (DRAWS, len(mine)))
        follows = [np.corrcoef(mine[p], expected[p])[0, 1] for p in pick]
        gaps = np.nanmean(west[pick], 1) - np.nanmean(east[pick], 1)
        return {
            "people": len(mine),
            "people_west_and_east": [int(np.isfinite(west).sum()), int(np.isfinite(east).sum())],
            "correlation_with_the_map": self._with_interval(np.corrcoef(mine, expected)[0, 1], follows),
            "west_minus_east": self._with_interval(np.nanmean(west) - np.nanmean(east), gaps),
        }

    @staticmethod
    def _with_interval(value, draws):
        low, high = np.nanpercentile(draws, [2.5, 97.5])
        return [round(float(v), 3) for v in (value, low, high)]
