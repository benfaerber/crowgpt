"""Other ways to guess how a new place sounds: regions drawn by hand, and a map with no borders."""

import hashlib
from collections import Counter

import numpy as np

FOLDS = 10
SIX = "six hand-drawn regions"
SIDES = "hand-drawn West, East and Pacific Northwest"


class Folds:
    """Tiles dealt into folds, with each person owned by the fold of their home tile."""

    def __init__(self, voices, deal, count=FOLDS):
        self.count = count
        fold = {t: self._fold(deal, t) for t in set(voices.tile) | set(voices.home)}
        self.place = np.array([fold[t] for t in voices.tile])
        self.owner = np.array([fold[t] for t in voices.home])

    def _fold(self, deal, tile):
        digest = hashlib.sha256(f"0331|{deal}|{tile}".encode()).hexdigest()
        return int(digest[:8], 16) % self.count

    def __iter__(self):
        for fold in range(self.count):
            fit = (self.place != fold) & (self.owner != fold)
            held = (self.place == fold) & (self.owner == fold)
            if held.any():
                yield fit, held


def squared_error(values, guess):
    return np.nan_to_num((values - guess) ** 2)


class HandDrawn:
    """Groups fixed in advance by a rule on latitude and longitude."""

    def __init__(self, name, attribute):
        self.name, self.attribute = name, attribute

    def predictions(self, fit, held):
        base = np.nanmean(fit.values, 0)
        mine, theirs = getattr(fit, self.attribute), getattr(held, self.attribute)
        guess = np.tile(base, (len(held), 1))
        for name in np.unique(mine):
            average = np.nanmean(fit.values[mine == name], 0)
            guess[theirs == name] = np.where(np.isfinite(average), average, base)
        return {self.name: guess}


class Smooth:
    """Each place guessed from every hexagon, weighted by people and by closeness."""

    def __init__(self, voices):
        self.base = np.nanmean(voices.values, 0)
        values = voices.values - self.base
        have = np.isfinite(values)
        self.centres, place = np.unique(voices.centre, axis=0, return_inverse=True)
        count = len(self.centres)
        self.total = np.stack(
            [np.bincount(place, np.where(h, v, 0), count) for v, h in zip(values.T, have.T)], 1
        )
        self.seen = np.stack([np.bincount(place, h, count) for h in have.T], 1)

    def predict(self, centres, reach):
        found, back = np.unique(centres, axis=0, return_inverse=True)
        gap = found[:, None] - self.centres[None]
        square = gap[..., 0] ** 2 + gap[..., 1] ** 2
        weight = np.exp(-(square - square.min(1, keepdims=True)) / (2 * reach**2))
        return (self.base + (weight @ self.total) / (weight @ self.seen))[back]


class Borderless:
    """The smooth map, with its reach chosen without looking at the held-out places."""

    NAME = "no borders"
    REACHES = (150, 300, 600, 1200)
    INNER = 5

    def __init__(self):
        self.chosen = Counter()

    def predictions(self, fit, held):
        reach = min(self.REACHES, key=lambda r: self._error(fit, r))
        self.chosen[reach] += 1
        return {self.NAME: Smooth(fit).predict(held.centre, reach)}

    def _error(self, voices, reach):
        total = 0.0
        for fit, held in Folds(voices, "inner", self.INNER):
            inside, outside = voices.take(fit), voices.take(held)
            guess = Smooth(inside).predict(outside.centre, reach)
            total += squared_error(outside.values, guess).sum()
        return total
