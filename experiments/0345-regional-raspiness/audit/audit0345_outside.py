"""Test 6 again with the audit's own map, and whether the close-recordings map is the same map."""

import json

import numpy as np
from audit0345_data import EAST_REGIONS, HARMONIC, HERE, WEST_REGIONS, AuditRows, region
from audit0345_recompute import KernelMap, PersonPlaces
from measure import MEASURED, stored
from outside import Outsiders
from places import Albers, HexGrid
from scipy.stats import spearmanr

DRAWS = 4000


class XenoCantoCheck:
    """People found only in Xeno-canto: their harmonic contrast as measured against the map of the two archives."""

    def __init__(self, rows):
        outsiders, done = Outsiders(), stored(MEASURED)
        project, grid = Albers(), HexGrid()
        raw = np.array([np.nanmedian(done[r.id]["measures"], 0)[HARMONIC] for r in outsiders.rows])
        centres = np.array([grid.centre(grid.cell(*project(a, b))) for a, b in zip(outsiders.lat, outsiders.lng)])
        guess = KernelMap(PersonPlaces(rows.person, rows.cell, rows.harmonic)).at(centres)
        place = np.array([region(a, b) for a, b in zip(outsiders.lat, outsiders.lng)])
        people, who = np.unique(outsiders.person, return_inverse=True)
        count = np.bincount(who)
        self.mine, self.expected = np.bincount(who, raw) / count, np.bincount(who, guess) / count
        self.west = self._side(who, raw, np.isin(place, WEST_REGIONS), len(people))
        self.east = self._side(who, raw, np.isin(place, EAST_REGIONS), len(people))
        self.coast = self._side(who, raw, place == "Pacific Northwest", len(people))
        self.recordings = len(raw)

    @staticmethod
    def _side(who, values, mask, count):
        seen = np.bincount(who[mask], minlength=count)
        return np.where(seen > 0, np.bincount(who[mask], values[mask], count) / np.maximum(seen, 1), np.nan)

    def report(self):
        pick = np.random.default_rng(11).integers(0, len(self.mine), (DRAWS, len(self.mine)))
        follows = [np.corrcoef(self.mine[p], self.expected[p])[0, 1] for p in pick]
        gaps = np.nanmean(self.west[pick], 1) - np.nanmean(self.east[pick], 1)
        inside = {}
        for name, side in (("east", self.east), ("west", self.west)):
            have = np.isfinite(side)
            inside[name] = round(float(np.corrcoef(self.mine[have], self.expected[have])[0, 1]), 3)
        return {
            "recordings": self.recordings,
            "people": int(len(self.mine)),
            "people_west_east_coast": [int(np.isfinite(s).sum()) for s in (self.west, self.east, self.coast)],
            "correlation_with_the_map": self._interval(np.corrcoef(self.mine, self.expected)[0, 1], follows),
            "rank_correlation_with_the_map": round(float(spearmanr(self.mine, self.expected)[0]), 3),
            "correlation_inside_one_side": inside,
            "west_minus_east_db": self._interval(np.nanmean(self.west) - np.nanmean(self.east), gaps),
            "average_db": {
                "west": round(float(np.nanmean(self.west)), 2),
                "east": round(float(np.nanmean(self.east)), 2),
                "coast": round(float(np.nanmean(self.coast)), 2),
            },
            "spread_of_what_the_map_expects_db": round(float(self.expected.std()), 2),
            "spread_of_the_people_db": round(float(self.mine.std()), 2),
        }

    @staticmethod
    def _interval(value, draws):
        low, high = np.nanpercentile(draws, [2.5, 97.5])
        return [round(float(v), 3) for v in (value, low, high)]


class SameMap:
    """The experiment's own committed map layers, compared hexagon by hexagon, weighted by people."""

    def __init__(self):
        chart = json.loads((HERE.parent / "map.json").read_text())["hexagons"]
        self.people = np.array([h["people"] for h in chart], float)
        self.layers = {k: np.array([h[k] for h in chart]) for k in ("harmonic_db", "close_db", "without_pitch_db")}

    def correlation(self, a, b):
        w = self.people / self.people.sum()
        x, y = (self.layers[k] - (w * self.layers[k]).sum() for k in (a, b))
        return round(float((w * x * y).sum() / np.sqrt((w * x * x).sum() * (w * y * y).sum())), 3)

    def report(self):
        return {
            "hexagons": int(len(self.people)),
            "whole_and_close": self.correlation("harmonic_db", "close_db"),
            "whole_and_without_pitch": self.correlation("harmonic_db", "without_pitch_db"),
            "spread_db": {k: round(float(v.std()), 2) for k, v in self.layers.items()},
        }


def main():
    found = {"xeno_canto": XenoCantoCheck(AuditRows()).report(), "map_layers": SameMap().report()}
    (HERE / "audit0345_outside.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))


if __name__ == "__main__":
    main()
