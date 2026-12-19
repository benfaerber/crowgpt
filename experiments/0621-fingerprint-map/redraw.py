"""Draw a map from half the recordists and again from the other half: do the two agree?"""

import warnings

import numpy as np

SEED = 621
SPLITS, RESAMPLES, FEWEST, KEPT = 200, 1000, 4, 3


class Sheet:
    """Voices laid on hexagons: whose each one is, its hexagon, each hexagon's side, and which hexagons touch."""

    def __init__(self, person, cell, cells, side):
        self.person, self.cell, self.cells, self.side = person, cell, cells, side
        dq, dr = (cells[:, None] - cells[None]).transpose(2, 0, 1)
        self.touching = (abs(dq) + abs(dr) + abs(dq + dr)) == 2

    def means(self, values, chosen):
        """Each hexagon's average over the chosen voices that have a value, and how many of them there were."""
        have = chosen & np.isfinite(values).all(1)
        count = np.bincount(self.cell[have], minlength=len(self.cells))
        total = [np.bincount(self.cell[have], values[have, k], len(self.cells)) for k in range(values.shape[1])]
        return np.stack(total, 1) / np.maximum(count, 1)[:, None], count

    def dealt(self, rng, group):
        """The same voices handed to hexagons at random, each staying among hexagons of its own group."""
        cell, mine = self.cell.copy(), group[self.cell]
        for g in np.unique(mine):
            rows = np.flatnonzero(mine == g)
            cell[rows] = cell[rng.permutation(rows)]
        return Sheet(self.person, cell, self.cells, self.side)


class Halves:
    """Random halves of the recordists, the same for every view."""

    def __init__(self, people, splits=SPLITS, seed=SEED):
        rng = np.random.default_rng(seed)
        self.first = np.array([rng.permutation(people) < people // 2 for _ in range(splits)])


class Frame:
    """Which hexagons are in the picture, and whether each side's average is taken off them first."""

    def __init__(self, name, sheet, only=None, by_side=False):
        self.name = name
        self.allowed = np.ones(len(sheet.cells), bool) if only is None else sheet.side == only
        self.group = sheet.side if by_side else np.zeros(len(sheet.cells), int)
        self.dealing = sheet.side if by_side or only is not None else self.group

    def centred(self, means, ok):
        out = np.full(means.shape, np.nan)
        for g in np.unique(self.group[ok]):
            mine = ok & (self.group == g)
            out[mine] = means[mine] - means[mine].mean(0)
        return out


class Drawn:
    """One view's two half-maps in every split, along the first half's own directions."""

    def __init__(self, first, second, near, added, carried):
        self.first = first
        self.against = {"agreement": second, "neighbours": near, "background_added": added, "twins_at_donor": carried}
        self.hexagons = float(np.isfinite(second[..., 0]).sum(1).mean())
        rng = np.random.default_rng(SEED)
        cells = first.shape[1]
        self.weights = rng.multinomial(cells, np.full(cells, 1 / cells), RESAMPLES).astype(float)

    def _correlation(self, other, weights):
        """Correlation over hexagons in every split, averaged over splits; one row per set of hexagon weights."""
        both = np.isfinite(self.first) & np.isfinite(other)
        x, y, m = np.where(both, self.first, 0.0), np.where(both, other, 0.0), both.astype(float)

        def total(values):
            return np.einsum("bc,sck->bsk", weights, values)

        n = np.maximum(total(m), 1e-12)
        cov = total(x * y) - total(x) * total(y) / n
        spread = (total(x * x) - total(x) ** 2 / n) * (total(y * y) - total(y) ** 2 / n)
        with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            r = np.where(spread > 1e-18, cov / np.sqrt(np.maximum(spread, 1e-18)), np.nan)
            return np.nanmean(r, 1)

    def value(self, kind):
        return self._correlation(self.against[kind], np.ones((1, self.first.shape[1])))[0]

    def draws(self, kind):
        return self._correlation(self.against[kind], self.weights)

    def report(self, kind, directions=KEPT):
        value, draws = self.value(kind), self.draws(kind)
        return [self._with_interval(value[k], draws[:, k]) for k in range(directions) if np.isfinite(value[k])]

    def over(self, other, kind):
        """This view's first direction less another's, over the same splits and the same resampled hexagons."""
        return self._with_interval(
            self.value(kind)[0] - other.value(kind)[0], self.draws(kind)[:, 0] - other.draws(kind)[:, 0]
        )

    @staticmethod
    def _with_interval(value, draws):
        low, high = np.nanpercentile(draws, [2.5, 97.5])
        return [round(float(v), 3) for v in (value, low, high)]


class Redraw:
    def __init__(self, sheet, halves):
        self.sheet, self.halves = sheet, halves

    def of(self, frame, values, added=None, carried=None):
        shape = (len(self.halves.first), len(self.sheet.cells), KEPT)
        first, second, near, extra, moved = (np.full(shape, np.nan) for _ in range(5))
        for s, chosen in enumerate(self.halves.first):
            here = chosen[self.sheet.person]
            (m0, n0), (m1, n1) = self.sheet.means(values, here), self.sheet.means(values, ~here)
            ok = frame.allowed & (n0 >= FEWEST) & (n1 >= FEWEST)
            if ok.sum() < 3:
                continue
            a0 = frame.centred(m0, ok)
            axes = np.linalg.svd(a0[ok], full_matrices=False)[2][:KEPT]
            k = len(axes)
            first[s, :, :k], second[s, :, :k] = a0 @ axes.T, frame.centred(m1, ok) @ axes.T
            near[s] = self._neighbours(second[s], ok)
            for target, rows in ((extra, added), (moved, carried)):
                if rows is not None:
                    m, n = self.sheet.means(rows, ~here)
                    target[s, :, :k] = frame.centred(m, ok & (n >= FEWEST)) @ axes.T
        return Drawn(first, second, near, extra, moved)

    def _neighbours(self, drawn, ok):
        """Each hexagon's neighbours' average in the other half's map."""
        touching = self.sheet.touching & ok[None]
        count = touching.sum(1)
        with np.errstate(invalid="ignore", divide="ignore"):
            out = (touching @ np.nan_to_num(drawn)) / count[:, None]
        out[(count == 0) | ~ok] = np.nan
        return np.where(np.isfinite(drawn), out, np.nan)
