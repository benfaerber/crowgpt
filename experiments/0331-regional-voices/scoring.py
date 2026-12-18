"""Score ways of guessing a new place on places that took no part in the fitting."""

import numpy as np
from cuts import MOST_GROUPS, DataDrawn
from rivals import Folds, squared_error

DEALS = 5


class Trial:
    """Every voice guessed by maps fitted without its tile and without its person."""

    def __init__(self, voices, models, deals=DEALS, tick=None):
        self.voices = voices
        shape = voices.values.shape
        self.base, self.error = np.zeros(shape), {}
        self.tested = np.zeros(len(voices), int)
        for deal in range(deals):
            for fit, held in Folds(voices, deal):
                inside, outside = voices.take(fit), voices.take(held)
                self.tested[held] += 1
                self.base[held] += squared_error(outside.values, np.nanmean(inside.values, 0))
                for model in models:
                    for name, guess in model.predictions(inside, outside).items():
                        slot = self.error.setdefault(name, np.zeros(shape))
                        slot[held] += squared_error(outside.values, guess)
                if tick:
                    tick()


class Skill:
    """One minus error over the error of guessing the average, with tiles drawn again for intervals."""

    DRAWS = 2000

    def __init__(self, trial, seed=331):
        tiles, where = np.unique(trial.voices.tile, return_inverse=True)
        self.base = self._by_tile(trial.base, where, len(tiles))
        self.error = {k: self._by_tile(v, where, len(tiles)) for k, v in trial.error.items()}
        self.pick = np.random.default_rng(seed).integers(0, len(tiles), (self.DRAWS, len(tiles)))

    @staticmethod
    def _by_tile(error, where, count):
        return np.stack([np.bincount(where, column, count) for column in error.T], 1)

    def _draws(self, name, measure):
        columns = slice(None) if measure is None else [measure]
        error, base = self.error[name][:, columns].sum(1), self.base[:, columns].sum(1)
        return (
            1 - error.sum() / base.sum(),
            1 - error[self.pick].sum(1) / base[self.pick].sum(1),
        )

    def of(self, name, against=None, measure=None):
        """Skill, or skill beyond another model's, as estimate, low and high."""
        value, draws = self._draws(name, measure)
        if against:
            other, theirs = self._draws(against, measure)
            value, draws = value - other, draws - theirs
        low, high = np.percentile(draws, [2.5, 97.5])
        return [round(float(v), 4) for v in (value, low, high)]

    def groups_accepted(self, most=MOST_GROUPS, drawn=DataDrawn):
        steps, groups = self.steps(most, drawn), 1
        while groups < most and steps[groups + 1][1] > 0:
            groups += 1
        return groups

    def steps(self, most=MOST_GROUPS, drawn=DataDrawn):
        return {
            k: self.of(drawn.name(k), against=drawn.name(k - 1)) for k in range(2, most + 1)
        }
