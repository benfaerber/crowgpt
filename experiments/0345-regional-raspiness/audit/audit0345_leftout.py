"""The pooled map on left-out tiles, the audit's own way: reach fixed at 300 km, folds dealt by a seeded shuffle."""

import json
from collections import Counter, defaultdict

import numpy as np
from audit0345_data import HERE, AuditRows
from audit0345_recompute import KernelMap, PersonPlaces, Recompute

FOLDS, DEALS, DRAWS = 10, 5, 2000


class LeftOutTiles:
    def __init__(self, voices):
        self.voices = voices
        tally = defaultdict(Counter)
        for who, tile in zip(voices.person, voices.tile):
            tally[who][tile] += 1
        self.home = np.array([max(sorted(tally[who]), key=tally[who].get) for who in voices.person])
        self.tiles = np.unique(np.concatenate([voices.tile, self.home]))

    def _errors(self, seed):
        v = self.voices
        fold = dict(zip(self.tiles, np.random.default_rng(seed).permutation(len(self.tiles)) % FOLDS))
        place = np.array([fold[t] for t in v.tile])
        owner = np.array([fold[t] for t in self.home])
        base, error = np.zeros(len(v.values)), np.zeros(len(v.values))
        for k in range(FOLDS):
            fit, held = (place != k) & (owner != k), (place == k) & (owner == k)
            if not held.any():
                continue
            inside = self._take(fit)
            guess = KernelMap(inside).at(v.centre[held])
            base[held] = (v.values[held] - np.nanmean(inside.values)) ** 2
            error[held] = (v.values[held] - guess) ** 2
        return base, error

    def _take(self, keep):
        other = object.__new__(PersonPlaces)
        for name in ("person", "cell", "values", "centre", "tile"):
            setattr(other, name, getattr(self.voices, name)[keep])
        return other

    def skill(self):
        base, error = np.zeros(len(self.voices.values)), np.zeros(len(self.voices.values))
        for deal in range(DEALS):
            b, e = self._errors(deal)
            base, error = base + b, error + e
        tiles, where = np.unique(self.voices.tile, return_inverse=True)
        base, error = np.bincount(where, base, len(tiles)), np.bincount(where, error, len(tiles))
        pick = np.random.default_rng(99).integers(0, len(tiles), (DRAWS, len(tiles)))
        draws = 1 - error[pick].sum(1) / base[pick].sum(1)
        low, high = np.percentile(draws, [2.5, 97.5])
        return [round(float(v), 4) for v in (1 - error.sum() / base.sum(), low, high)]


def main():
    rows, study = AuditRows(), Recompute()
    every = np.ones(len(rows), bool)
    found = {
        "whole": LeftOutTiles(study.voices(rows.harmonic, every)).skill(),
        "as_measured": LeftOutTiles(study.voices(rows.harmonic_raw, every)).skill(),
        "close_recordings": LeftOutTiles(study.voices(rows.harmonic, study.close())).skill(),
    }
    (HERE / "audit0345_leftout.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found))


if __name__ == "__main__":
    main()
