"""Part D: maps with geography dealt away, and maps with a rougher West planted at several sizes, through the audit's own test 1."""

import json
from collections import defaultdict
from multiprocessing import Pool

import numpy as np
from audit0345_data import ARCHIVES, EAST_REGIONS, HERE, AuditRows, region
from audit0345_recompute import PersonPlaces, TransferSkill

WORKERS = 16
DEALT = 200
PLANTED = 50
SIZES = (0.70, 0.35, 0.175)


class SidedPlaces(PersonPlaces):
    """Person-by-hexagon values that also know which side of the continent each one is on."""

    def __init__(self, person, cell, values, lat, lng):
        super().__init__(person, cell, values)
        rows = defaultdict(list)
        for i, key in enumerate(zip(person, map(tuple, cell))):
            rows[key].append(i)
        keys = sorted(rows)
        self.east = np.array(
            [region(lat[rows[k]].mean(), lng[rows[k]].mean()) in EAST_REGIONS for k in keys]
        )

    def with_values(self, values):
        other = object.__new__(SidedPlaces)
        other.__dict__.update(self.__dict__)
        other.values = values
        return other

    def dealt(self, rng):
        """Whole people swapped among people with as many hexagons; lone sizes go in with the singles."""
        mine = defaultdict(list)
        for i, who in enumerate(self.person):
            mine[who].append(i)
        decks = defaultdict(list)
        for rows in mine.values():
            decks[len(rows)].append(rows)
        singles = list(decks.pop(1, []))
        for size in [s for s, deck in decks.items() if len(deck) == 1]:
            singles += [[i] for i in decks.pop(size)[0]]
        decks[1] = singles
        values = self.values.copy()
        for deck in decks.values():
            deck = np.array(deck)
            values[deck] = self.values[deck[rng.permutation(len(deck))]]
        return self.with_values(values)

    def west_lowered(self, by):
        return self.with_values(np.where(self.east, self.values, self.values - by))


class Worker:
    pairs = spread = None

    @classmethod
    def start(cls):
        r = AuditRows()
        every = np.ones(len(r), bool)
        cls.spread = cls._voices(r, every).spread_inside_hexagons()
        cls.pairs = [
            (cls._voices(r, r.archive == fit), cls._voices(r, r.only_in(held)))
            for fit, held in (ARCHIVES, ARCHIVES[::-1])
        ]

    @staticmethod
    def _voices(r, keep):
        return SidedPlaces(r.person[keep], r.cell[keep], r.harmonic[keep], r.lat[keep], r.lng[keep])

    @classmethod
    def one(cls, job):
        seed, size = job
        rng = np.random.default_rng([345345, seed, int(size * 1000)])
        out = []
        for inside, outside in cls.pairs:
            a, b = inside.dealt(rng), outside.dealt(rng)
            if size:
                a, b = a.west_lowered(size * cls.spread), b.west_lowered(size * cls.spread)
            out.append(TransferSkill(a, b, seed=seed).report()["skill"])
        return size, out


def tally(found):
    skills = np.array(found)
    passes = skills[:, :, 1] > 0
    return {
        "maps": len(found),
        "passing_from_A_to_B": int(passes[:, 0].sum()),
        "passing_from_B_to_A": int(passes[:, 1].sum()),
        "passing_both": int(passes.all(1).sum()),
        "average_skill": [round(float(v), 4) for v in skills[:, :, 0].mean(0)],
        "largest_skill": [round(float(v), 4) for v in skills[:, :, 0].max(0)],
        "share_of_maps_with_skill_above_zero": [round(float(v), 3) for v in (skills[:, :, 0] > 0).mean(0)],
    }


def main():
    jobs = [(seed, 0.0) for seed in range(DEALT)] + [(seed, size) for size in SIZES for seed in range(PLANTED)]
    found = defaultdict(list)
    with Pool(WORKERS, initializer=Worker.start) as pool:
        for size, skills in pool.imap_unordered(Worker.one, jobs, chunksize=4):
            found[size].append(skills)
    Worker.start()
    report = {
        "spread_db": round(Worker.spread, 3),
        "no_geography": tally(found[0.0]),
        "planted_west": {
            f"{size} spreads ({size * Worker.spread:.2f} dB)": tally(found[size]) for size in SIZES
        },
    }
    (HERE / "audit0345_dealt.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
