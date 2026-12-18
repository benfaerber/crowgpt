"""The plan's tests: the whole map across archives and on left-out tiles, named places, and what other measures explain."""

import numpy as np
from callmap import APPALACHIA, ARCHIVES, AROUND_IT, REACH_KM  # isort: skip

from contrasts import Contrast, PickedByEye
from rivals import Borderless, Smooth, squared_error
from scoring import Skill, Trial
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold

FEWEST = 5


class MapScore:
    """A borderless map drawn from some voices, scored on others, tiles drawn again for the interval."""

    TILE_DRAWS = 2000

    def __init__(self, inside, outside, seed=345):
        guess = Smooth(inside).predict(outside.centre, REACH_KM)
        level = np.nanmean(outside.values, 0)
        centred = guess - np.nanmean(guess, 0) + level
        tiles, where = np.unique(outside.tile, return_inverse=True)
        self.base = np.bincount(where, squared_error(outside.values, level)[:, 0], len(tiles))
        self.error = np.bincount(where, squared_error(outside.values, centred)[:, 0], len(tiles))
        self.pick = np.random.default_rng(seed).integers(0, len(tiles), (self.TILE_DRAWS, len(tiles)))
        self.people = len(np.unique(outside.person))

    @property
    def skill(self):
        return float(1 - self.error.sum() / self.base.sum())

    def interval(self):
        draws = 1 - self.error[self.pick].sum(1) / self.base[self.pick].sum(1)
        return [float(v) for v in np.percentile(draws, [2.5, 97.5])]

    def report(self):
        low, high = self.interval()
        return {"people_scored": self.people, "skill": [round(v, 4) for v in (self.skill, low, high)]}


class AcrossArchives:
    """Test 1: the map of one archive scored on the people only the other has."""

    def __init__(self, recordings):
        self.recordings = recordings

    def pairs(self, values, keep=None):
        r = self.recordings
        base = np.ones(len(values), bool) if keep is None else keep
        for fit, held in (ARCHIVES, ARCHIVES[::-1]):
            inside = r.voices_of(values, base & (r.archive == fit))
            outside = r.voices_of(values, base & r.only_in(held))
            yield f"drawn from {fit}, scored on {held}", inside, outside

    def scores(self, values, keep=None):
        return {name: MapScore(a, b).report() for name, a, b in self.pairs(values, keep)}


class LeftOutTiles:
    """Both archives pooled: the borderless map scored on tiles and people it was drawn without."""

    def __init__(self, recordings):
        self.recordings = recordings

    def skill(self, values, keep=None):
        voices = self.recordings.voices_of(values, keep)
        return Skill(Trial(voices, [Borderless()])).of(Borderless.NAME)


class Gap(Contrast):
    """0344's contrast, reported in whatever unit the measure has."""

    def report(self):
        if min(self.people) < FEWEST:
            return {"people": self.people, "gap": None}
        low, high = np.nanpercentile(self._gap(self.pick), [2.5, 97.5])
        return {
            "people": self.people,
            "gap": round(float(self._gap(slice(None))), 3),
            "low": round(float(low), 3),
            "high": round(float(high), 3),
        }


class Places:
    """Test 2: the places the page names, each against what it was compared with on pitch."""

    def __init__(self, recordings):
        self.recordings = r = recordings
        east, west = r.side == "East", r.side == "West"
        coast = r.region == "Pacific Northwest"
        self.pairs = {
            "West against East": (west, east),
            "Pacific Northwest coast against the West": (coast, west),
            "Pacific Northwest coast against the East": (coast, east),
        }
        for name, states in PickedByEye.PLACES.items():
            here = east & np.isin(r.state, list(states))
            self.pairs[f"{name} against the rest of the East"] = (here, east & ~here)
        self.pairs["Appalachian piece against the pieces it touches"] = (
            r.piece == APPALACHIA,
            np.isin(r.piece, AROUND_IT),
        )

    def report(self, values, keep=None):
        return {name: self.one(name, values, keep) for name in self.pairs}

    def one(self, name, values, keep=None):
        here, there = self.pairs[name]
        return {a: self._gap(values, here, there, a, keep) for a in ARCHIVES + ("both",)}

    def _gap(self, values, here, there, archive, keep):
        use = np.isfinite(values) if keep is None else keep & np.isfinite(values)
        if archive != "both":
            use = use & (self.recordings.archive == archive)
        return Gap(self.recordings.person[use], values[use], here[use], there[use]).report()


def excludes_zero(found):
    return found["gap"] is not None and (found["low"] > 0 or found["high"] < 0)


def same_sign_in_both(found):
    gaps = [found[a] for a in ARCHIVES]
    if any(g["gap"] is None for g in gaps):
        return False
    return all(g["low"] > 0 for g in gaps) or all(g["high"] < 0 for g in gaps)


class Unexplained:
    """Test 5: what a line through other measures, fitted on other people of the same archive, leaves over."""

    FOLDS = 10

    def __init__(self, recordings):
        self.recordings = recordings

    def of(self, target, others):
        r = self.recordings
        y, out = r.measure(target), np.full(len(r.person), np.nan)
        x = np.stack([r.measure(name) for name in others], 1)
        missing = ~np.isfinite(x)
        x = np.hstack([np.where(missing, 0.0, x), missing[:, missing.any(0)]])
        for archive in ARCHIVES:
            mine = np.flatnonzero((r.archive == archive) & np.isfinite(y))
            for train, test in GroupKFold(self.FOLDS).split(x[mine], y[mine], r.person[mine]):
                line = LinearRegression().fit(x[mine[train]], y[mine[train]])
                out[mine[test]] = y[mine[test]] - line.predict(x[mine[test]])
        return out

    def share_explained(self, target, others):
        left, y = self.of(target, others), self.recordings.measure(target)
        have = np.isfinite(left)
        return round(float(1 - np.var(left[have]) / np.var(y[have])), 3)


class TwoMeasures:
    """How far two measures go together: across people inside one hexagon, and across the two maps."""

    DRAWS = 2000

    def __init__(self, recordings, first, second):
        self.a = recordings.voices_of(recordings.measure(first))
        self.b = recordings.voices_of(recordings.measure(second))

    def inside_hexagons(self):
        _, place = np.unique(self.a.cell, axis=0, return_inverse=True)
        left = [self._centred(v.values[:, 0], place) for v in (self.a, self.b)]
        have = np.isfinite(left[0]) & np.isfinite(left[1])
        people, who = np.unique(self.a.person[have], return_inverse=True)
        x, y = left[0][have], left[1][have]
        rows = [np.flatnonzero(who == i) for i in range(len(people))]
        rng = np.random.default_rng(345)
        draws = []
        for _ in range(self.DRAWS):
            pick = np.concatenate([rows[i] for i in rng.integers(0, len(rows), len(rows))])
            draws.append(np.corrcoef(x[pick], y[pick])[0, 1])
        low, high = np.percentile(draws, [2.5, 97.5])
        return [round(float(v), 3) for v in (np.corrcoef(x, y)[0, 1], low, high)]

    @staticmethod
    def _centred(values, place):
        have = np.isfinite(values)
        count = np.bincount(place[have], minlength=place.max() + 1)
        mean = np.bincount(place[have], values[have], place.max() + 1) / np.maximum(count, 1)
        return np.where(count[place] > 1, values - mean[place], np.nan)

    def between_maps(self, fewest=3):
        centres, place = np.unique(self.a.centre, axis=0, return_inverse=True)
        people = np.array([len(set(self.a.person[place == i])) for i in range(len(centres))])
        enough = people >= fewest
        maps = [Smooth(v).predict(centres[enough], REACH_KM)[:, 0] for v in (self.a, self.b)]
        weight = people[enough] / people[enough].sum()
        centred = [m - (weight * m).sum() for m in maps]
        cov = (weight * centred[0] * centred[1]).sum()
        return round(float(cov / np.sqrt((weight * centred[0] ** 2).sum() * (weight * centred[1] ** 2).sum())), 3)
