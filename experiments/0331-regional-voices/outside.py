"""Xeno-canto people found in no other archive, scored once against the fixed map."""

import json
import sys
from collections import defaultdict

import numpy as np
from hexvoices import EAST, HERE, PITCH, WEST, Albers, HexGrid, Recordings, region

from catalogue import Catalogue, kilometres
from measure import MEASURED, extracted, stored
from table import APART_DAYS, COPY, NEAR_KM, Copies

OUTSIDE = "C"
DRAWS, SHUFFLES = 2000, 10000


class Outsiders:
    """Recordings by people only Xeno-canto knows, none of them a copy of the others' files."""

    def __init__(self):
        catalogue, done, cut = Catalogue(), stored(MEASURED), extracted()
        archives = defaultdict(set)
        for r in catalogue.recordings:
            archives[r.person].add(r.archive)
        known = [
            r
            for r in catalogue.recordings
            if r.archive != OUTSIDE and "sha" in cut.get(r.id, ())
        ]
        mine = [
            r
            for r in catalogue.recordings
            if r.archive == OUTSIDE and archives[r.person] == {OUTSIDE} and r.id in done
        ]
        self.counts = {"measured": len(mine)}
        self.rows = self._without_copies(mine, known, cut)
        self.counts["without copies"] = len(self.rows)
        self.person = np.array([r.person for r in self.rows])
        self.lat = np.array([r.lat for r in self.rows])
        self.lng = np.array([r.lng for r in self.rows])
        self.pitch = np.array([np.nanmedian(done[r.id]["measures"], 0)[PITCH] for r in self.rows])
        keep = np.isfinite(self.pitch)
        self.counts["with a pitch"] = int(keep.sum())
        self.rows = [r for r, k in zip(self.rows, keep) if k]
        self.person, self.lat, self.lng, self.pitch = (
            v[keep] for v in (self.person, self.lat, self.lng, self.pitch)
        )

    @staticmethod
    def _without_copies(mine, known, cut):
        shas = {cut[r.id]["sha"] for r in known}
        lat, lng = (np.array([getattr(r, k) for r in known]) for k in ("lat", "lng"))
        day = np.array([r.day.toordinal() for r in known])
        kept = []
        for r in mine:
            if cut[r.id]["sha"] in shas:
                continue
            shas.add(cut[r.id]["sha"])
            away = kilometres(r.lat, r.lng, lat, lng)
            close = (away < NEAR_KM) | ((away < 50) & (np.abs(day - r.day.toordinal()) <= APART_DAYS))
            if any(
                Copies.match(cut[r.id]["trace"], cut[known[j].id]["trace"]) > COPY
                for j in np.flatnonzero(close)
            ):
                continue
            kept.append(r)
        return kept


class PersonMeans:
    """One value per person among the recordings picked out."""

    def __init__(self, person, value, which):
        names, code = np.unique(person[which], return_inverse=True)
        self.values = np.bincount(code, value[which]) / np.bincount(code)


class Gap:
    """West minus East in pitch, over person averages, by 0326's hand-drawn line."""

    def __init__(self, outsiders, seed=331):
        side = np.array([region(a, b) for a, b in zip(outsiders.lat, outsiders.lng)])
        self.west = PersonMeans(outsiders.person, outsiders.pitch, np.isin(side, WEST)).values
        self.east = PersonMeans(outsiders.person, outsiders.pitch, np.isin(side, EAST)).values
        self.rng = np.random.default_rng(seed)

    def result(self):
        gap = self.west.mean() - self.east.mean()
        draws = [
            self.rng.choice(self.west, len(self.west)).mean()
            - self.rng.choice(self.east, len(self.east)).mean()
            for _ in range(DRAWS)
        ]
        both, n = np.concatenate([self.west, self.east]), len(self.west)
        dealt = np.array(
            [(d := self.rng.permutation(both))[:n].mean() - d[n:].mean() for _ in range(SHUFFLES)]
        )
        low, high = np.percentile(draws, [2.5, 97.5])
        return {
            "people_west": len(self.west),
            "people_east": len(self.east),
            "west_hz": round(float(440 * 2 ** (self.west.mean() / 12)), 1),
            "east_hz": round(float(440 * 2 ** (self.east.mean() / 12)), 1),
            "gap_semitones": round(float(gap), 2),
            "low": round(float(low), 2),
            "high": round(float(high), 2),
            "p_as_low_by_chance": round(float((1 + np.sum(dealt <= gap)) / (1 + SHUFFLES)), 4),
            "standard_error": round(float(np.std(draws)), 2),
        }


class AgainstTheMap:
    """Does a person's pitch follow the group the fixed map puts them in?"""

    def __init__(self, outsiders, seed=331):
        chart = json.loads((HERE / "map.json").read_text())
        results = json.loads((HERE / "results.json").read_text())
        spread = chart["pitch_spread_semitones"]
        level = [g["average_in_spreads"]["pitch"] * spread for g in results["map"]["groups"]]
        centres = np.array([[h["x"], -h["y"]] for h in chart["hexagons"]], float)
        group = np.array([h["group"] for h in chart["hexagons"]])
        project, grid = Albers(), HexGrid()
        where = np.array(
            [grid.centre(grid.cell(*project(a, b))) for a, b in zip(outsiders.lat, outsiders.lng)]
        )
        gap = where[:, None] - centres[None]
        placed = group[np.hypot(gap[..., 0], gap[..., 1]).argmin(1)]
        people, code = np.unique(
            np.char.add(np.char.add(outsiders.person, "|"), placed.astype(str)), return_inverse=True
        )
        self.pitch = np.bincount(code, outsiders.pitch) / np.bincount(code)
        self.group = np.array([int(p.split("|")[1]) for p in people])
        self.who = np.array([p.split("|")[0] for p in people])
        self.expected = np.array(level)[self.group]
        self.rng = np.random.default_rng(seed)

    def result(self):
        if len(np.unique(self.group)) < 2:
            return {"people_by_group": self._people(), "correlation": None}
        real = np.corrcoef(self.pitch, self.expected)[0, 1]
        names, code = np.unique(self.who, return_inverse=True)
        members = [np.flatnonzero(code == i) for i in range(len(names))]
        draws = []
        for _ in range(DRAWS):
            take = np.concatenate([members[i] for i in self.rng.integers(0, len(names), len(names))])
            if len(np.unique(self.group[take])) > 1:
                draws.append(np.corrcoef(self.pitch[take], self.expected[take])[0, 1])
        dealt = np.array(
            [np.corrcoef(self.rng.permutation(self.pitch), self.expected)[0, 1] for _ in range(SHUFFLES)]
        )
        low, high = np.percentile(draws, [2.5, 97.5])
        return {
            "people_by_group": self._people(),
            "pitch_hz_by_group": {
                str(g): round(float(440 * 2 ** (self.pitch[self.group == g].mean() / 12)), 1)
                for g in np.unique(self.group)
            },
            "correlation": round(float(real), 3),
            "low": round(float(low), 3),
            "high": round(float(high), 3),
            "p_as_high_by_chance": round(float((1 + np.sum(dealt >= real)) / (1 + SHUFFLES)), 4),
        }

    def _people(self):
        return {str(g): int((self.group == g).sum()) for g in np.unique(self.group)}


def main():
    target = HERE / "outside.json"
    if not (HERE / "LOCK.md").exists():
        sys.exit("The map is not fixed yet: write LOCK.md first.")
    if target.exists():
        sys.exit(f"Already scored once:\n{target.read_text()}")
    outsiders = Outsiders()
    results = {
        "recordings": outsiders.counts,
        "people": len(np.unique(outsiders.person)),
        "west_minus_east": Gap(outsiders).result(),
        "against_the_map": AgainstTheMap(outsiders).result(),
    }
    target.write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    Recordings.CACHE.exists() or sys.exit("Run run.py first.")
    main()
