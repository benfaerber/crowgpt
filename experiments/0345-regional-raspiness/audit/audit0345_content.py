"""Claim 1: what is in the map? Its across-archive skill inside one side at a time, and against three plain averages."""

import json

import numpy as np
from audit0345_data import ARCHIVES, EAST_REGIONS, HERE, WEST_REGIONS, AuditRows, region
from audit0345_recompute import KernelMap, PersonPlaces, TILE_DRAWS
from places import Albers, HexGrid


class SidedVoices(PersonPlaces):
    """Person-by-hexagon values with the side of the continent each hexagon's centre falls on."""

    SIDES = ("East", "West", "coast")

    def __init__(self, person, cell, values):
        super().__init__(person, cell, values)
        self.side = np.array([self._side(tuple(c)) for c in self.cell])

    _memo = {}

    @classmethod
    def _side(cls, cell):
        if cell not in cls._memo:
            cls._memo[cell] = cls._locate(cell)
        return cls._memo[cell]

    @staticmethod
    def _locate(cell):
        x, y = HexGrid().centre(cell)
        lat, lng = InverseAlbers.of(x, y)
        name = region(lat, lng)
        return "East" if name in EAST_REGIONS else "West" if name in WEST_REGIONS else "coast"


class InverseAlbers:
    """Latitude and longitude of a point of 0330's projection, found by search."""

    project = Albers()

    @classmethod
    def of(cls, x, y):
        lat, lng = 40.0, -96.0
        for _ in range(60):
            px, py = cls.project(lat, lng)
            ax, ay = cls.project(lat + 0.01, lng)
            bx, by = cls.project(lat, lng + 0.01)
            jac = np.array([[(ax - px) / 0.01, (bx - px) / 0.01], [(ay - py) / 0.01, (by - py) / 0.01]])
            step = np.linalg.solve(jac, [x - px, y - py])
            lat, lng = lat + step[0], lng + step[1]
        return lat, lng


class Scores:
    """Skill of several guesses on the same scored people, tiles drawn again."""

    def __init__(self, outside, seed=21):
        self.outside = outside
        self.tiles, self.where = np.unique(outside.tile, return_inverse=True)
        self.pick = np.random.default_rng(seed).integers(0, len(self.tiles), (TILE_DRAWS, len(self.tiles)))

    def _by_tile(self, squares, keep):
        return np.bincount(self.where[keep], squares[keep], len(self.tiles))

    def skill(self, guess, keep=None, against=None):
        o = self.outside
        keep = np.ones(len(o.values), bool) if keep is None else keep
        level = o.values[keep].mean()
        centred = guess - guess[keep].mean() + level
        error = self._by_tile((o.values - centred) ** 2, keep)
        if against is None:
            base = self._by_tile((o.values - level) ** 2, keep)
        else:
            other = against - against[keep].mean() + level
            base = self._by_tile((o.values - other) ** 2, keep)
        with np.errstate(all="ignore"):
            draws = 1 - error[self.pick].sum(1) / base[self.pick].sum(1)
        low, high = np.nanpercentile(draws, [2.5, 97.5])
        return [round(float(v), 4) for v in (1 - error.sum() / base.sum(), low, high)]


class Content:
    def __init__(self):
        self.rows = AuditRows()

    def _voices(self, keep):
        r = self.rows
        return SidedVoices(r.person[keep], r.cell[keep], r.harmonic[keep])

    def one(self, fit, held):
        r = self.rows
        inside, outside = self._voices(r.archive == fit), self._voices(r.only_in(held))
        smooth = KernelMap(inside).at(outside.centre)
        steps = np.zeros(len(outside.values))
        for side in SidedVoices.SIDES:
            steps[outside.side == side] = inside.values[inside.side == side].mean()
        two = np.where(outside.side == "East", inside.values[inside.side == "East"].mean(), inside.values[inside.side != "East"].mean())
        scores = Scores(outside)
        out = {
            "people_scored_by_side": {s: len(set(outside.person[outside.side == s])) for s in SidedVoices.SIDES},
            "borderless map, everyone": scores.skill(smooth),
            "three plain averages (East, West, coast), everyone": scores.skill(steps),
            "two plain averages (East, the rest), everyone": scores.skill(two),
            "borderless map beyond the three averages": scores.skill(smooth, against=steps),
        }
        for side in SidedVoices.SIDES:
            out[f"borderless map, scored inside the {side} only"] = scores.skill(smooth, outside.side == side)
        out["borderless map, scored inside the West and coast together"] = scores.skill(smooth, outside.side != "East")
        east_only = KernelMap(self._take(inside, inside.side == "East")).at(outside.centre)
        out["map drawn from the East alone, scored inside the East"] = scores.skill(east_only, outside.side == "East")
        return out

    @staticmethod
    def _take(voices, keep):
        other = object.__new__(PersonPlaces)
        for name in ("person", "cell", "values", "centre", "tile"):
            setattr(other, name, getattr(voices, name)[keep])
        return other

    def report(self):
        return {f"drawn from {fit}, scored on {held}": self.one(fit, held) for fit, held in (ARCHIVES, ARCHIVES[::-1])}


def main():
    found = Content().report()
    (HERE / "audit0345_content.json").write_text(json.dumps(found, indent=1) + "\n")
    for direction, part in found.items():
        print("##", direction)
        for name, value in part.items():
            print(f"  {name}: {value}")


if __name__ == "__main__":
    main()
