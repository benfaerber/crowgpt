"""Where a region sits between two others, two ways that share no code with `dials.Distances`.

`Apart` takes what noise adds to a squared distance off by formula, each recordist one vote, no halves.
`Halved` multiplies differences from two halves, like the author's, but the halves can be map blocks or areas, so a
feature that lives in one place does not count as the region's.
"""

import numpy as np
from audit0623_common import Fisher, Front


class Space:
    """Where distances are taken: the strongest directions, standardised, the spread inside classes made round. Fitted on some rows, used on any."""

    def __init__(self, directions=64, made_round=True, ridge=1e-3, scaled=True):
        self.directions, self.made_round, self.ridge, self.scaled = directions, made_round, ridge, scaled

    def fit(self, x, label):
        kept = label >= 0
        self.front = Front(self.directions).fit(x[kept])
        if not self.scaled:
            self.front.scale = np.ones_like(self.front.scale)
        self.fisher = Fisher(self.front(x[kept]), label[kept], self.ridge) if self.made_round else None
        return self

    def __call__(self, x):
        z = self.front(x)
        return self.fisher.rounded(z) if self.fisher else z


class Units:
    """One average per recordist per class."""

    def __init__(self, z, person, label):
        kept = label >= 0
        people, who = np.unique(person[kept], return_inverse=True)
        self.classes = int(label.max()) + 1
        cells, cell = np.unique(who * self.classes + label[kept], return_inverse=True)
        self.rows = np.bincount(cell).astype(float)
        self.mean = np.zeros((len(cells), z.shape[1]))
        np.add.at(self.mean, cell, z[kept])
        self.mean /= self.rows[:, None]
        self.who, self.cls, self.people = cells // self.classes, cells % self.classes, len(people)


def place(apart, start, end, middle):
    """How far along the line from start to end the middle falls, and how far off it squared, as shares of the line."""
    line, near = apart[..., start, end], apart[..., middle, start]
    along = (near + line - apart[..., middle, end]) / (2 * line)
    return along, near / line - along**2


def off_the_plane(apart, base, others, middle):
    """Squared distance from the middle to the flat through base and the others, from squared distances alone."""
    def inner(i, j):
        return (apart[i, base] + apart[j, base] - apart[i, j]) / 2

    gram = np.array([[inner(i, j) for j in others] for i in others])
    reach = np.array([inner(middle, j) for j in others])
    return apart[middle, base] - reach @ np.linalg.solve(gram, reach)


def interval(value, draws):
    low, high = np.nanpercentile(draws, [2.5, 97.5])
    return [round(float(v), 3) for v in (value, low, high)]


class Apart:
    """Squared distances between class averages with the noise of each average taken off by formula.

    `votes` is "recordists" (a class average is the mean of its recordists' means) or "recordings".
    """

    def __init__(self, units, votes="recordists", draws=400, seed=11):
        self.units = units
        self.vote = np.ones(len(units.rows)) if votes == "recordists" else units.rows
        self.weights = np.random.default_rng(seed).multinomial(units.people, np.full(units.people, 1 / units.people), draws).astype(float)

    def squared(self, weight=None, corrected=True):
        u = self.units
        times = np.ones(u.people) if weight is None else weight
        means, noise = [], []
        for c in range(u.classes):
            mine = u.cls == c
            often, vote = times[u.who[mine]], self.vote[mine]
            mass, count = (often * vote).sum(), often.sum()
            mean = (often * vote) @ u.mean[mine] / mass
            spread = ((u.mean[mine] - mean) ** 2).sum(1)
            means.append(mean)
            noise.append((often * vote**2 * spread).sum() / mass**2 * count / max(count - 1, 1))
        means, noise = np.array(means), np.array(noise)
        out = ((means[:, None] - means[None]) ** 2).sum(-1) - corrected * (noise[:, None] + noise[None])
        np.fill_diagonal(out, 0)
        return out

    def resampled(self):
        return np.array([self.squared(w) for w in self.weights])

    def read(self, measure):
        """A number read off the squared distances, with an interval.

        Recordists drawn again scatter around the averages as they stand, noise and all, so the draws centre on the
        number read without the correction. The interval is the draws moved by the gap between that and the estimate.
        """
        value, as_it_stands = measure(self.squared()), measure(self.squared(corrected=False))
        draws = np.array([measure(again) for again in self.resampled()])
        return interval(value, draws - (as_it_stands - value))

    def where(self, start, end, middle):
        apart = self.squared()
        off = self.read(lambda a: place(a, start, end, middle)[1])
        return {
            "line_squared": round(float(apart[start, end]), 3),
            "along": self.read(lambda a: place(a, start, end, middle)[0]),
            "off_squared": off,
            "off": round(float(np.sqrt(max(off[0], 0))), 3),
            "off_squared_in_spreads": self.read(lambda a: place(a, start, end, middle)[1] * a[start, end]),
        }


class Halved:
    """Squared distances as products of differences from two halves, recordings weighing the same.

    Rows are kept in cells of one recordist in one piece of the map. A halving gives every cell a side; a cell can be
    left out of a halving, which is how a recordist who recorded on both sides of a halving of the map is kept in one.
    """

    def __init__(self, z, person, label, piece, draws=300, seed=13):
        kept = label >= 0
        self.classes = int(label.max()) + 1
        self.people, who = np.unique(person[kept], return_inverse=True)
        self.pieces, where = np.unique(piece[kept], return_inverse=True)
        cells, cell = np.unique(who * len(self.pieces) + where, return_inverse=True)
        self.who, self.at = cells // len(self.pieces), cells % len(self.pieces)
        self.total = np.zeros((len(cells), self.classes, z.shape[1]))
        np.add.at(self.total, (cell, label[kept]), z[kept])
        self.count = np.zeros((len(cells), self.classes))
        np.add.at(self.count, (cell, label[kept]), 1)
        rows = np.zeros((len(self.people), len(self.pieces)))
        np.add.at(rows, (who, where), 1)
        self.home = rows.argmax(1)
        self.rng = np.random.default_rng(seed)
        self.weights = self.rng.multinomial(len(self.people), np.full(len(self.people), 1 / len(self.people)), draws).astype(float)

    def _means(self, mass):
        total = np.einsum("u,ucd->cd", mass, self.total)
        return total / np.maximum(mass @ self.count, 1e-12)[:, None]

    def squared(self, sides, weight=None):
        """`sides` is a list of (side, kept) pairs over cells; the answer is averaged over them."""
        often = (np.ones(len(self.people)) if weight is None else weight)[self.who]
        out = np.zeros((self.classes,) * 2)
        for side, kept in sides:
            one, other = self._means(often * (side & kept)), self._means(often * (~side & kept))
            out += ((one[:, None] - one[None]) * (other[:, None] - other[None])).sum(-1)
        return out / len(sides)

    def by_recordist(self, halvings=20):
        everyone = np.ones(len(self.who), bool)
        return [((self.rng.random(len(self.people)) < 0.5)[self.who], everyone) for _ in range(halvings)]

    def by_piece(self, halvings=40):
        """Whole pieces of the map on one side or the other; a recordist counts only where their home piece's side is."""
        out = []
        for _ in range(halvings):
            side = self.rng.random(len(self.pieces)) < 0.5
            out.append((side[self.at], side[self.at] == side[self.home[self.who]]))
        return out

    def by_recordist_but(self, cls, chosen, halvings=20):
        """Recordists halved at random, except one class, which is split into the chosen pieces and the rest.

        Pieces must not straddle classes. A recordist of that class counts in it only, and only in their home part of it.
        """
        mine = self.count[:, cls] > 0
        inside = np.isin(self.pieces[self.at], chosen)
        at_home = inside == np.isin(self.pieces[self.home[self.who]], chosen)
        of_class = np.zeros(len(self.people), bool)
        of_class[self.who[mine]] = True
        kept = np.where(mine, at_home, ~of_class[self.who])
        out = []
        for _ in range(halvings):
            side = (self.rng.random(len(self.people)) < 0.5)[self.who]
            out.append((np.where(mine, inside != (self.rng.random() < 0.5), side), kept))
        return out

    def where(self, sides, start, end, middle):
        apart = self.squared(sides)
        again = np.array([self.squared(sides, w) for w in self.weights])
        along, off = place(apart, start, end, middle)
        along_draws, off_draws = place(again, start, end, middle)
        return {
            "line_squared": round(float(apart[start, end]), 3),
            "along": interval(along, along_draws),
            "off_squared": interval(off, off_draws),
            "off": round(float(np.sqrt(max(off, 0))), 3),
        }
