"""Part A: the across-archive skills and the place contrasts, recomputed without the experiment's modules."""

import json
from collections import Counter, defaultdict

import numpy as np
from audit0345_data import ARCHIVES, HERE, NAMES, AuditRows, PersonGap, by_archive, show
from places import HexGrid

REACH_KM = 300
TILE_DRAWS = 2000


class PersonPlaces:
    """One value per person and hexagon, with the hexagon's centre and its two-by-two tile."""

    def __init__(self, person, cell, values):
        rows = defaultdict(list)
        for i, key in enumerate(zip(person, map(tuple, cell))):
            rows[key].append(i)
        keys = sorted(rows)
        grid = HexGrid()
        self.person = np.array([k[0] for k in keys])
        self.cell = np.array([k[1] for k in keys])
        self.values = np.array([np.nanmean(values[rows[k]]) for k in keys])
        self.centre = np.array([grid.centre(k[1]) for k in keys])
        self.tile = np.array([f"{k[1][0] // 2}:{k[1][1] // 2}" for k in keys])

    def spread_inside_hexagons(self):
        _, place = np.unique(self.cell, axis=0, return_inverse=True)
        place = place.ravel()
        squares, freedom = 0.0, 0
        for p in np.unique(place):
            mine = self.values[place == p]
            mine = mine[np.isfinite(mine)]
            if len(mine) > 1:
                squares += ((mine - mine.mean()) ** 2).sum()
                freedom += len(mine) - 1
        return float(np.sqrt(squares / freedom))

    def pair_differences(self):
        """Absolute differences between every two people of one hexagon."""
        _, place = np.unique(self.cell, axis=0, return_inverse=True)
        place = place.ravel()
        found = []
        for p in np.unique(place):
            mine = self.values[place == p]
            mine = mine[np.isfinite(mine)]
            if len(mine) > 1:
                a, b = np.triu_indices(len(mine), 1)
                found.append((np.abs(mine[a] - mine[b]), len(mine)))
        return found


class KernelMap:
    """A place guessed from every hexagon's people, weighted by a Gaussian of distance."""

    def __init__(self, voices, reach=REACH_KM):
        self.reach = reach
        self.base = float(np.nanmean(voices.values))
        have = np.isfinite(voices.values)
        self.centres, place = np.unique(voices.centre[have], axis=0, return_inverse=True)
        place = place.ravel()
        self.total = np.bincount(place, voices.values[have] - self.base, len(self.centres))
        self.seen = np.bincount(place, minlength=len(self.centres)).astype(float)

    def at(self, centres):
        out = np.empty(len(centres))
        for i, (x, y) in enumerate(centres):
            square = (self.centres[:, 0] - x) ** 2 + (self.centres[:, 1] - y) ** 2
            weight = np.exp(-(square - square.min()) / (2 * self.reach**2))
            out[i] = self.base + (weight * self.total).sum() / (weight * self.seen).sum()
        return out


class TransferSkill:
    """A map drawn from some people, scored on others around their own average."""

    def __init__(self, inside, outside, reach=REACH_KM, seed=7):
        guess = KernelMap(inside, reach).at(outside.centre)
        level = np.nanmean(outside.values)
        guess = guess - guess.mean() + level
        tiles, where = np.unique(outside.tile, return_inverse=True)
        self.base = np.bincount(where, np.nan_to_num((outside.values - level) ** 2), len(tiles))
        self.error = np.bincount(where, np.nan_to_num((outside.values - guess) ** 2), len(tiles))
        self.people = len(set(outside.person))
        self.seed = seed

    def report(self):
        pick = np.random.default_rng(self.seed).integers(0, len(self.base), (TILE_DRAWS, len(self.base)))
        draws = 1 - self.error[pick].sum(1) / self.base[pick].sum(1)
        low, high = np.percentile(draws, [2.5, 97.5])
        skill = 1 - self.error.sum() / self.base.sum()
        return {"people_scored": self.people, "skill": [round(float(v), 4) for v in (skill, low, high)]}


class Recompute:
    def __init__(self):
        self.rows = AuditRows()

    def voices(self, values, keep):
        r = self.rows
        return PersonPlaces(r.person[keep], r.cell[keep], values[keep])

    def across(self, values, keep=None, drop_shared_from_map=False):
        r = self.rows
        keep = np.ones(len(r), bool) if keep is None else keep
        out = {}
        for fit, held in (ARCHIVES, ARCHIVES[::-1]):
            drawn = keep & (r.archive == fit)
            if drop_shared_from_map:
                drawn &= ~r.in_both()
            inside, outside = self.voices(values, drawn), self.voices(values, keep & r.only_in(held))
            out[f"drawn from {fit}, scored on {held}"] = TransferSkill(inside, outside).report()
        return out

    def places(self, values, keep=None):
        return {
            name: by_archive(self.rows, values, here, there, keep, draws=4000)
            for name, (here, there) in self.rows.planned_pairs().items()
        }

    def close(self):
        r = self.rows
        keep = np.zeros(len(r), bool)
        for archive in ARCHIVES:
            mine = r.archive == archive
            keep |= mine & (r.snr >= np.median(r.snr[mine]))
        return keep

    def yardstick(self):
        """How much people of one hexagon differ, said several ways."""
        r = self.rows
        voices = self.voices(r.harmonic, np.ones(len(r), bool))
        pairs = voices.pair_differences()
        every = np.concatenate([d for d, _ in pairs])
        weights = np.concatenate([np.full(len(d), 2 / (n - 1)) for d, n in pairs])
        order = np.argsort(every)
        cumulative = np.cumsum(weights[order]) / weights.sum()
        raw = self.voices(r.harmonic_raw, np.ones(len(r), bool))
        singles = Counter(Counter(r.person).values())
        return {
            "spread_inside_hexagons_db": round(voices.spread_inside_hexagons(), 3),
            "spread_inside_hexagons_as_measured_db": round(raw.spread_inside_hexagons(), 3),
            "pairs_of_people_in_one_hexagon": int(len(every)),
            "pair_difference_db_every_pair": self._pairs(every, np.ones(len(every))),
            "pair_difference_db_each_person_counted_once": self._pairs(every, weights)
            | {"median": round(float(every[order][np.searchsorted(cumulative, 0.5)]), 3)},
            "people_with_one_recording": singles[1],
            "people": len(set(r.person)),
        }

    def in_spreads(self):
        """Every measure's gap between the planned places, in units of its own spread inside hexagons."""
        r, out = self.rows, {}
        for name in NAMES:
            values = r.measure(name)
            spread = self.voices(values, np.ones(len(r), bool)).spread_inside_hexagons()
            out[name] = {
                place: round(PersonGap(r.person, values, here, there, 10).report()["gap"] / spread, 2)
                for place, (here, there) in r.planned_pairs().items()
            }
        return out

    def everything_outside_the_east(self):
        r = self.rows
        gap = PersonGap(r.person, r.harmonic, ~r.east, r.east, 2000).report()
        return gap | {"in_spreads": round(gap["gap"] / self.yardstick()["spread_inside_hexagons_db"], 2)}

    @staticmethod
    def _pairs(gaps, weights):
        return {
            "median": round(float(np.median(gaps)), 3),
            "mean": round(float(np.average(gaps, weights=weights)), 3),
            "root_mean_square": round(float(np.sqrt(np.average(gaps**2, weights=weights))), 3),
        }


def main():
    study = Recompute()
    r = study.rows
    found = {
        "counts": {
            "recordings": len(r),
            "people": len(set(r.person)),
            "people_in_both_archives": len(set(r.person[r.in_both()])),
            "average_as_measured_db": round(float(np.nanmean(r.harmonic_raw)), 2),
        },
        "yardstick": study.yardstick(),
        "every_measure_in_its_own_spreads": study.in_spreads(),
        "everything_outside_the_east_against_the_east": study.everything_outside_the_east(),
        "pitch_across_archives": study.across(r.measure("pitch")),
        "harmonic_across_archives": study.across(r.harmonic),
        "harmonic_across_archives_as_measured": study.across(r.harmonic_raw),
        "harmonic_across_archives_close": study.across(r.harmonic, study.close()),
        "harmonic_across_archives_map_drawn_without_shared_people": study.across(
            r.harmonic, drop_shared_from_map=True
        ),
        "places": study.places(r.harmonic),
        "places_as_measured": study.places(r.harmonic_raw),
        "places_close": study.places(r.harmonic, study.close()),
        "places_without_people_in_both_archives": study.places(r.harmonic, ~r.in_both()),
    }
    (HERE / "audit0345_recompute.json").write_text(json.dumps(found, indent=1) + "\n")
    for name in found:
        print("##", name)
        if name.startswith("places"):
            for place, gaps in found[name].items():
                show(place, gaps)
        else:
            print(json.dumps(found[name], indent=1))


if __name__ == "__main__":
    main()
