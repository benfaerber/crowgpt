"""The audit's own left-out-places test: voices, tiles, maps to guess from, and skill.

Written from PLAN.md, not from the experiment's code.
"""

import hashlib
from collections import defaultdict

import numpy as np
from crowtable import Hexagons, hand_drawn_region, km, side

GRID = Hexagons()
FEWEST = 3
REACHES = (150, 300, 600, 1200)


class Voices:
    """One person in one hexagon: the average of their recordings there, in person-to-person spreads."""

    def __init__(self, values, cell, person, home, lat, lng, spread):
        self.values, self.cell, self.person, self.home = values, cell, person, home
        self.lat, self.lng, self.spread = lat, lng, spread
        self.tile = cell // 2
        self.centre = GRID.centres(cell)

    @classmethod
    def of(cls, person, cell, lat, lng, measures):
        members = defaultdict(list)
        tiles = defaultdict(lambda: defaultdict(int))
        for i, (who, (q, r)) in enumerate(zip(person, cell.tolist())):
            members[who, q, r].append(i)
            tiles[who][q // 2, r // 2] += 1
        keys = sorted(members)
        with np.errstate(all="ignore"):
            values = np.array([np.nanmean(measures[members[k]], 0) for k in keys])
        home = {who: max(sorted(count), key=count.get) for who, count in tiles.items()}
        voices = cls(
            values,
            np.array([[q, r] for _, q, r in keys]),
            np.array([who for who, _, _ in keys]),
            np.array([home[who] for who, _, _ in keys]),
            np.array([lat[members[k]].mean() for k in keys]),
            np.array([lng[members[k]].mean() for k in keys]),
            None,
        )
        voices.spread = voices.spread_inside_hexagons()
        voices.values = voices.values / voices.spread
        return voices

    def spread_inside_hexagons(self):
        _, place = np.unique(self.cell, axis=0, return_inverse=True)
        place = place.ravel()
        out = []
        for column in self.values.T:
            have = np.isfinite(column)
            squares, freedom = 0.0, 0
            for p in np.unique(place[have]):
                part = column[have & (place == p)]
                squares += ((part - part.mean()) ** 2).sum()
                freedom += len(part) - 1
            out.append(np.sqrt(squares / freedom))
        return np.array(out)

    def __len__(self):
        return len(self.values)

    def take(self, which):
        out = Voices(
            self.values[which], self.cell[which], self.person[which], self.home[which],
            self.lat[which], self.lng[which], self.spread,
        )
        return out

    def with_values(self, values):
        return Voices(values, self.cell, self.person, self.home, self.lat, self.lng, self.spread)

    @property
    def region(self):
        return np.array([hand_drawn_region(a, b) for a, b in zip(self.lat, self.lng)])

    @property
    def side(self):
        return np.array([side(name) for name in self.region])

    def people_index(self):
        found = defaultdict(list)
        for i, who in enumerate(self.person):
            found[who].append(i)
        return found

    def dealt(self, rng):
        """Whole people swapped among the places of people with as many voices, so geography is gone."""
        decks = defaultdict(list)
        for rows in self.people_index().values():
            decks[len(rows)].append(rows)
        singles = decks.pop(1, [])
        for size in [s for s, deck in decks.items() if len(deck) == 1]:
            singles += [[row] for row in decks.pop(size)[0]]
        decks[1] = singles
        values = self.values.copy()
        for deck in decks.values():
            deck = np.array(deck)
            values[deck] = self.values[deck[rng.permutation(len(deck))]]
        return self.with_values(values)

    def shifted(self, where, column, by):
        values = self.values.copy()
        values[where, column] += by
        return self.with_values(values)


class Deal:
    """Tiles dealt into folds; a person belongs to the fold of the tile holding most of their recordings."""

    def __init__(self, voices, name, folds=10, hashed=True, buffer=0, tile_size=1, apart_km=0):
        self.folds, self.buffer, self.apart_km = folds, buffer, apart_km
        self.lat, self.lng = voices.lat, voices.lng
        tiles = {tuple(t) for t in (voices.tile // tile_size).tolist()} | {
            tuple(t) for t in (voices.home // tile_size).tolist()
        }
        if hashed:
            fold = {t: self._hash(name, t) for t in tiles}
        else:
            order = sorted(tiles)
            rng = np.random.default_rng([977, name if isinstance(name, int) else sum(map(ord, str(name)))])
            fold = dict(zip(order, (rng.permutation(len(order)) % folds).tolist()))
        self.place = np.array([fold[tuple(t)] for t in (voices.tile // tile_size).tolist()])
        self.owner = np.array([fold[tuple(t)] for t in (voices.home // tile_size).tolist()])
        self.cell = voices.cell

    def _hash(self, name, tile):
        digest = hashlib.sha256(f"0331|{name}|{tile[0]}:{tile[1]}".encode()).hexdigest()
        return int(digest[:8], 16) % self.folds

    def __iter__(self):
        for fold in range(self.folds):
            held = (self.place == fold) & (self.owner == fold)
            fit = (self.place != fold) & (self.owner != fold)
            if not held.any():
                continue
            if self.buffer:
                fit &= ~self._near(self.cell, self.cell[self.place == fold], self.buffer)
            if self.apart_km:
                fit &= ~self._within(fit, held)
            yield fit, held

    def _within(self, fit, held):
        """Fitting voices recorded within some distance of any held-out voice."""
        close = np.zeros(len(fit), bool)
        rows = np.flatnonzero(fit)
        for lat, lng in zip(self.lat[held], self.lng[held]):
            close[rows] |= km(lat, lng, self.lat[rows], self.lng[rows]) < self.apart_km
        return close

    @staticmethod
    def _near(cells, kept_out, steps):
        kept_out = np.unique(kept_out, axis=0)
        return (Hexagons.steps(cells[:, None, :], kept_out[None, :, :]) <= steps).any(1)


def squared(values, guess):
    return np.nan_to_num((values - guess) ** 2)


class HexSums:
    """Sums and counts of centred voices by hexagon."""

    def __init__(self, voices):
        self.base = np.nanmean(voices.values, 0)
        centred = voices.values - self.base
        self.cells, place = np.unique(voices.cell, axis=0, return_inverse=True)
        place = place.ravel()
        have = np.isfinite(centred)
        count = len(self.cells)
        self.total = np.stack([np.bincount(place, np.where(h, v, 0.0), count) for v, h in zip(centred.T, have.T)], 1)
        self.seen = np.stack([np.bincount(place, h.astype(float), count) for h in have.T], 1)
        self.people = np.bincount(place, minlength=count)
        self.centres = GRID.centres(self.cells)
        self.place = place


class SmoothMap:
    """A place guessed from all hexagons, each weighted by its people and a bell curve of distance."""

    def __init__(self, voices):
        self.sums = HexSums(voices)

    def at(self, centres, reach):
        found, back = np.unique(centres, axis=0, return_inverse=True)
        gap = found[:, None, :] - self.sums.centres[None, :, :]
        square = (gap**2).sum(2)
        weight = np.exp(-(square - square.min(1, keepdims=True)) / (2 * reach**2))
        top, bottom = weight @ self.sums.total, weight @ self.sums.seen
        return (self.sums.base + top / np.maximum(bottom, 1e-12))[back.ravel()]


class Borderless:
    """The smooth map with its reach picked on tiles inside the fitting set."""

    name = "no borders"

    def __init__(self, reaches=REACHES, inner=5, hashed=True, buffer=0, apart_km=0):
        self.reaches, self.inner, self.hashed, self.buffer, self.apart_km = reaches, inner, hashed, buffer, apart_km
        self.picked = []

    def inner_error(self, voices, reach):
        total = 0.0
        for fit, held in Deal(voices, "inner", self.inner, self.hashed, self.buffer, apart_km=self.apart_km):
            inside, outside = voices.take(fit), voices.take(held)
            total += squared(outside.values, SmoothMap(inside).at(outside.centre, reach)).sum()
        return total

    def guesses(self, fit, held):
        reach = min(self.reaches, key=lambda r: self.inner_error(fit, r))
        self.picked.append(reach)
        return {self.name: SmoothMap(fit).at(held.centre, reach)}


class FixedReach:
    def __init__(self, reach):
        self.reach, self.name = reach, f"no borders, reach {reach} km"

    def guesses(self, fit, held):
        return {self.name: SmoothMap(fit).at(held.centre, self.reach)}


class HandDrawn:
    """Group averages for groups fixed by a rule on latitude and longitude."""

    def __init__(self, name, attribute):
        self.name, self.attribute = name, attribute

    def guesses(self, fit, held):
        base = np.nanmean(fit.values, 0)
        mine, theirs = getattr(fit, self.attribute), getattr(held, self.attribute)
        guess = np.tile(base, (len(held), 1))
        for label in np.unique(mine):
            with np.errstate(all="ignore"):
                average = np.nanmean(fit.values[mine == label], 0)
            guess[theirs == label] = np.where(np.isfinite(average), average, base)
        return {self.name: guess}


class SmoothInsideSides:
    """The hand-drawn sides kept as hard borders, with a smooth map fitted separately inside each."""

    def __init__(self, reach=300, attribute="side"):
        self.reach, self.attribute = reach, attribute
        self.name = f"smooth inside hand-drawn {attribute}s"

    def guesses(self, fit, held):
        mine, theirs = getattr(fit, self.attribute), getattr(held, self.attribute)
        guess = np.tile(np.nanmean(fit.values, 0), (len(held), 1))
        for label in np.unique(theirs):
            if (mine == label).sum() >= FEWEST:
                guess[theirs == label] = SmoothMap(fit.take(mine == label)).at(held.centre[theirs == label], self.reach)
        return {self.name: guess}


class Neighbours:
    """Pairs of hexagons that may join: within two steps, plus the closest pair of any pieces left apart."""

    def __init__(self, cells, centres, reach=2):
        steps = Hexagons.steps(cells[:, None, :], cells[None, :, :])
        a, b = np.nonzero(np.triu(steps <= reach, 1))
        self.pairs = set(zip(a.tolist(), b.tolist()))
        away = np.sqrt(((centres[:, None, :] - centres[None, :, :]) ** 2).sum(2))
        while True:
            piece = self._pieces(len(cells))
            if len(set(piece)) == 1:
                break
            apart = np.where(np.array(piece)[:, None] != np.array(piece)[None, :], away, np.inf)
            i, j = np.unravel_index(apart.argmin(), apart.shape)
            self.pairs.add((int(min(i, j)), int(max(i, j))))

    def _pieces(self, count):
        root = list(range(count))

        def find(x):
            while root[x] != x:
                root[x] = root[root[x]]
                x = root[x]
            return x

        for a, b in self.pairs:
            root[find(a)] = find(b)
        return [find(x) for x in range(count)]


class Joining:
    """Ward's rule on a graph: the neighbouring pair whose joining loses least goes first."""

    def __init__(self, means, weights, pairs):
        self.count = len(weights)
        mean = {i: np.array(m, float) for i, m in enumerate(means)}
        weight = {i: float(w) for i, w in enumerate(weights)}
        beside = defaultdict(set)
        for a, b in pairs:
            beside[a].add(b)
            beside[b].add(a)

        def loss(a, b):
            gap = mean[a] - mean[b]
            return weight[a] * weight[b] / (weight[a] + weight[b]) * float(gap @ gap)

        cost = {(a, b): loss(a, b) for a, b in sorted(pairs)}
        self.order = []
        while cost:
            a, b = min(cost, key=cost.get)
            self.order.append((a, b))
            mean[a] = (weight[a] * mean[a] + weight[b] * mean[b]) / (weight[a] + weight[b])
            weight[a] += weight[b]
            for other in beside.pop(b):
                cost.pop((min(b, other), max(b, other)), None)
                beside[other].discard(b)
                if other != a:
                    beside[other].add(a)
                    beside[a].add(other)
            for other in beside[a]:
                cost[min(a, other), max(a, other)] = loss(a, other)

    def labels(self, groups):
        label = np.arange(self.count)
        for a, b in self.order[: max(0, self.count - groups)]:
            label[label == label[b]] = label[a]
        return np.unique(label, return_inverse=True)[1]


class CutMap:
    """Hexagons with enough people, joined into one-piece groups; a new place takes the nearest one's group."""

    smooth_first = None

    def __init__(self, voices, reach=2, fewest=FEWEST):
        self.sums = sums = HexSums(voices)
        self.full = np.flatnonzero(sums.people >= fewest)
        self.cells, self.centres, self.people = sums.cells[self.full], sums.centres[self.full], sums.people[self.full]
        self.start = self._start(voices)
        self.joining = Joining(self.start, self.people, Neighbours(self.cells, self.centres, reach).pairs)
        self.home = self.nearest(voices.centre)
        self.centred = voices.values - sums.base

    def _start(self, voices):
        if self.smooth_first:
            return SmoothMap(voices).at(self.centres, self.smooth_first) - self.sums.base
        return (self.sums.total / np.maximum(self.sums.seen, 1))[self.full]

    def nearest(self, centres):
        found, back = np.unique(centres, axis=0, return_inverse=True)
        gap = found[:, None, :] - self.centres[None, :, :]
        return (gap**2).sum(2).argmin(1)[back.ravel()]

    def labels(self, groups):
        return self.joining.labels(groups)

    def averages(self, groups):
        label = self.labels(groups)[self.home]
        have = np.isfinite(self.centred)
        count = label.max() + 1
        total = np.stack([np.bincount(label, np.where(h, v, 0.0), count) for v, h in zip(self.centred.T, have.T)], 1)
        seen = np.stack([np.bincount(label, h.astype(float), count) for h in have.T], 1)
        return total / np.maximum(seen, 1)

    def at(self, centres, groups):
        return self.sums.base + self.averages(groups)[self.labels(groups)[self.nearest(centres)]]


class SmoothedCutMap(CutMap):
    smooth_first = 300


class DataDrawn:
    def __init__(self, most=10, kind=CutMap, label="groups"):
        self.most, self.kind, self.label = most, kind, label

    def name(self, groups):
        return f"{groups} {self.label}"

    def guesses(self, fit, held):
        cut = self.kind(fit)
        return {self.name(k): cut.at(held.centre, k) for k in range(1, self.most + 1)}


class Trial:
    """Every voice guessed by maps fitted without its tile and without its person, over several deals."""

    def __init__(self, voices, models, deals=range(5), hashed=True, buffer=0, tile_size=1, apart_km=0):
        self.voices = voices
        shape = voices.values.shape
        self.base, self.error = np.zeros(shape), {}
        self.tested = np.zeros(len(voices), int)
        self.fitted = []
        for deal in deals:
            for fit, held in Deal(voices, deal, hashed=hashed, buffer=buffer, tile_size=tile_size, apart_km=apart_km):
                inside, outside = voices.take(fit), voices.take(held)
                self.fitted.append(int(fit.sum()))
                self.tested[held] += 1
                self.base[held] += squared(outside.values, np.nanmean(inside.values, 0))
                for model in models:
                    for name, guess in model.guesses(inside, outside).items():
                        self.error.setdefault(name, np.zeros(shape))[held] += squared(outside.values, guess)


class Skill:
    """One minus error over the error of guessing the average, with whole tiles drawn again for intervals."""

    def __init__(self, trial, draws=2000, seed=7, unit="tile", block=1):
        voices = trial.voices
        if unit == "tile":
            key = voices.tile // block
        else:
            key = np.unique(getattr(voices, unit), return_inverse=True)[1].ravel()[:, None]
        self.units, where = np.unique(key, axis=0, return_inverse=True)
        self.where = where.ravel()
        count = len(self.units)
        self.base = self._sum(trial.base, count)
        self.error = {name: self._sum(error, count) for name, error in trial.error.items()}
        self.pick = np.random.default_rng(seed).integers(0, count, (draws, count))

    def _sum(self, error, count):
        return np.stack([np.bincount(self.where, column, count) for column in error.T], 1)

    def _parts(self, name, measures):
        columns = slice(None) if measures is None else list(measures)
        return self.error[name][:, columns].sum(1), self.base[:, columns].sum(1)

    def draws(self, name, measures=None, against=None):
        error, base = self._parts(name, measures)
        value = 1 - error.sum() / base.sum()
        again = 1 - error[self.pick].sum(1) / base[self.pick].sum(1)
        if against:
            other, others = self.draws(against, measures)
            return value - other, again - others
        return value, again

    def of(self, name, against=None, measures=None):
        value, again = self.draws(name, measures, against)
        low, high = np.percentile(again, [2.5, 97.5])
        return [round(float(v), 4) for v in (value, low, high)]

    def without_each_unit(self, name, against):
        """The difference in skill with each tile left out in turn: smallest and largest."""
        mine, base = self._parts(name, None)
        theirs, _ = self._parts(against, None)
        rest = base.sum() - base
        gaps = (theirs.sum() - theirs) / rest - (mine.sum() - mine) / rest
        return [round(float(gaps.min()), 4), round(float(gaps.max()), 4)]

    def accepted(self, drawn):
        groups = 1
        while groups < drawn.most and self.of(drawn.name(groups + 1), against=drawn.name(groups))[1] > 0:
            groups += 1
        return groups
