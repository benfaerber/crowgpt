"""The plan's tests 3 to 5: across archives, each group against its neighbours, and the places picked by eye."""

from collections import defaultdict

import numpy as np
from pitchmap import ARCHIVES, REACH_KM, SmoothCut  # isort: skip

from cuts import HexGraph
from rivals import Smooth, squared_error

DRAWS = 4000
FEWEST = 5


class AcrossArchives:
    """A map cut from one archive, scored on the other archive's own people."""

    TILE_DRAWS = 2000

    def __init__(self, recordings, most):
        self.recordings, self.most = recordings, most

    def scores(self):
        return {
            f"cut from {fit}, scored on {held}": self._one(fit, held)
            for fit, held in (ARCHIVES, ARCHIVES[::-1])
        }

    def _one(self, fit, held):
        inside = self.recordings.voices(keep=self.recordings.archive == fit)
        outside = self.recordings.voices(keep=self.recordings.only_in(held))
        cut = SmoothCut(inside)
        guesses = {f"{k} groups": cut.predict(k, outside.centre) for k in range(2, self.most + 1)}
        guesses["no borders"] = Smooth(inside).predict(outside.centre, REACH_KM)
        tiles, where = np.unique(outside.tile, return_inverse=True)
        pick = np.random.default_rng(344).integers(0, len(tiles), (self.TILE_DRAWS, len(tiles)))
        level = outside.values.mean(0)
        base = np.bincount(where, squared_error(outside.values, level)[:, 0], len(tiles))
        out = {"people_scored": len(np.unique(outside.person)), "voices_scored": len(outside)}
        for name, guess in guesses.items():
            centred = guess - guess.mean(0) + level
            error = np.bincount(where, squared_error(outside.values, centred)[:, 0], len(tiles))
            draws = 1 - error[pick].sum(1) / base[pick].sum(1)
            low, high = np.percentile(draws, [2.5, 97.5])
            out[name] = [round(float(v), 4) for v in (1 - error.sum() / base.sum(), low, high)]
        return out


class Contrast:
    """People's averages in one place against people's averages in another, people drawn again for the interval."""

    def __init__(self, person, values, here, there, seed=344):
        people, who = np.unique(person, return_inverse=True)
        self.means = [self._per_person(who, values, mask, len(people)) for mask in (here, there)]
        self.people = [int(np.isfinite(m).sum()) for m in self.means]
        self.pick = np.random.default_rng(seed).integers(0, len(people), (DRAWS, len(people)))

    @staticmethod
    def _per_person(who, values, mask, count):
        seen = np.bincount(who[mask], minlength=count)
        total = np.bincount(who[mask], values[mask], count)
        return np.where(seen > 0, total / np.maximum(seen, 1), np.nan)

    def _gap(self, rows):
        here, there = (np.nanmean(m[rows], -1) for m in self.means)
        return here - there

    def report(self):
        if min(self.people) < FEWEST:
            return {"people": self.people, "gap_semitones": None}
        low, high = np.nanpercentile(self._gap(self.pick), [2.5, 97.5])
        return {
            "people": self.people,
            "gap_semitones": round(float(self._gap(slice(None))), 2),
            "low": round(float(low), 2),
            "high": round(float(high), 2),
        }


def same_sign_in_both(found):
    gaps = [found[a] for a in ARCHIVES]
    if any(g["gap_semitones"] is None for g in gaps):
        return False
    return all(g["low"] > 0 for g in gaps) or all(g["high"] < 0 for g in gaps)


class Neighbours:
    """Each group of a cut against the groups it touches, one archive at a time."""

    def __init__(self, recordings, cut, labels):
        self.recordings, self.cut, self.labels = recordings, cut, labels
        self.touching = defaultdict(set)
        for a, b in HexGraph(cut.cells, cut.centres).edges:
            if labels[a] != labels[b]:
                self.touching[int(labels[a])].add(int(labels[b]))
                self.touching[int(labels[b])].add(int(labels[a]))

    def report(self):
        out = {str(g): {"touches": sorted(self.touching[g])} for g in range(int(self.labels.max()) + 1)}
        for archive in ARCHIVES + ("both",):
            keep = None if archive == "both" else self.recordings.archive == archive
            voices = self.recordings.voices(keep=keep)
            mine = self.labels[self.cut.nearest(voices.centre)]
            for group, found in out.items():
                here, there = mine == int(group), np.isin(mine, found["touches"])
                found[archive] = Contrast(voices.person, voices.values[:, 0], here, there).report()
        for found in out.values():
            found["same_sign_in_both_archives"] = same_sign_in_both(found)
        return out


class PickedByEye:
    """The three places seen on the map before the plan, each against the rest of the East."""

    PLACES = {
        "Florida": {"Florida"},
        "New England, the Maritimes and Quebec": {
            "Maine", "New Hampshire", "Vermont", "Massachusetts", "Rhode Island", "Connecticut",
            "New Brunswick", "Nova Scotia", "Prince Edward Island", "Québec", "Quebec",
        },
        "Georgia, the Carolinas, Alabama and Tennessee": {
            "Georgia", "South Carolina", "North Carolina", "Alabama", "Tennessee",
        },
    }
    REAL = "pitch, conditions removed"

    def __init__(self, recordings, east):
        self.recordings, self.east = recordings, east

    def report(self):
        r = self.recordings
        kinds = {self.REAL: r.pitch, "pitch as measured": r.raw}
        kinds.update({f"borrowed calls, set {n + 1}": twin for n, twin in enumerate(r.borrowed)})
        out = {}
        for place, states in self.PLACES.items():
            here = self.east & np.isin(r.all.state, list(states))
            there = self.east & ~here
            out[place] = {
                kind: {a: self._contrast(values[:, 0], here, there, a) for a in ARCHIVES + ("both",)}
                for kind, values in kinds.items()
            }
            out[place]["holds"] = self._holds(out[place])
        return out

    def _contrast(self, values, here, there, archive):
        keep = np.isfinite(values)
        if archive != "both":
            keep &= self.recordings.archive == archive
        person = self.recordings.all.person[keep]
        return Contrast(person, values[keep], here[keep], there[keep]).report()

    def _holds(self, found):
        real = found[self.REAL]
        if not same_sign_in_both(real):
            return False
        lower = real["both"]["gap_semitones"] < 0
        borrowed = [v["both"] for k, v in found.items() if k.startswith("borrowed")]
        return all(b["high"] >= 0 if lower else b["low"] <= 0 for b in borrowed)
