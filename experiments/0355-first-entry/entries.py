"""Compare speeds of entry before and during a possible exchange."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]

sys.path.extend(str(HERE.parent / path) for path in ("0341-within-five-seconds", "0353-perch-neighbors"))

from dataclasses import dataclass

import numpy as np
from phase import accept
from rooks import SECOND

HALF = SECOND // 2


@dataclass(frozen=True)
class Change:
    file: str
    a: int
    b: int
    gap: int
    quiet: int
    everyone: int
    no_notes: bool

    @property
    def day(self):
        return self.file[:8]


def changes(group, stem, marks):
    last = np.zeros(group.size, dtype=np.int64)
    prior_end = 0
    for p, m in enumerate(marks):
        if m.name in group.names:
            i = group.names.index(m.name)
            if m.start >= 5 * SECOND and prior_end <= m.start and m.call and p + 1 < len(marks):
                n = marks[p + 1]
                gap = n.start - m.end
                if n.call and n.name != m.name and 0 <= gap <= 2 * SECOND:
                    j = group.names.index(n.name)
                    quiet = m.start - max(last[i], last[j])
                    yield Change(
                        stem,
                        i,
                        j,
                        gap,
                        int(quiet),
                        m.start - prior_end,
                        accept(m, "not_social") and accept(n, "not_social"),
                    )
            last[i] = max(last[i], m.end)
        prior_end = max(prior_end, m.end)


def keep(m, mode, neighbors):
    if mode == "all":
        return True
    if mode == "ongoing":
        return m.quiet < 5 * SECOND
    if mode == "everyone":
        return m.everyone >= 5 * SECOND
    if mode == "ten":
        return m.quiet >= 10 * SECOND
    if m.quiet < 5 * SECOND:
        return False
    if mode == "neighbor":
        return neighbors[m.a, m.b] > 0
    if mode == "no_notes":
        return m.no_notes
    if mode == "guard":
        return m.gap >= 100000
    if mode not in ("main", "files", "reverse"):
        raise ValueError(mode)
    return True


def mate_matrix(g):
    a = np.zeros((g.size, g.size))
    for i, mates in g.partners.items():
        a[i, list(mates)] = 1
    return a


def ratio(a, b):
    return np.divide(a, b, out=np.zeros_like(a, dtype=float), where=b > 0)


class Contrast:
    """One vote per focal bird, averaged across its days with both delays."""

    def __init__(self, g, records, dates, mode="main", neighbors=None):
        # Day, conditioning bird, speed (quick first), other bird
        if mode == "files":
            dates = sorted({m.file for m in records})
        n = np.zeros((len(dates), g.size, 2, g.size), dtype=int)
        for m in records:
            if keep(m, mode, neighbors):
                t = dates.index(m.file if mode == "files" else m.day)
                i, j = (m.b, m.a) if mode == "reverse" else (m.a, m.b)
                n[t, i, int(m.gap > HALF), j] += 1
        self._populate(g, n)

    @classmethod
    def from_counts(cls, g, n):
        """Two event classes matched on day and focal bird."""
        if n.ndim != 4 or n.shape[1:] != (g.size, 2, g.size) or np.any(n < 0):
            raise ValueError("Require nonnegative counts by day, focal, class and other bird")
        instance = cls.__new__(cls)
        instance._populate(g, n)
        return instance

    def _populate(self, g, n):
        self.mates = mate_matrix(g)
        self.partnered = self.mates.sum(1) > 0
        self.groups = np.array([[i in parts for i in range(g.size)] for parts in g.units])
        self.counts = n
        sums = n.sum(axis=-1)
        self.pairable = (sums > 0).all(2)
        self.eligible = self.pairable & self.partnered[None, :]
        self.p = ratio(n, sums[:, :, :, None]) * self.pairable[:, :, None, None]
        self.per_day = (self.p * self.mates[None, :, None, :]).sum(3)
        self.means = ratio(self.per_day.sum(0), self.pairable.sum(0)[:, None])
        self.support = self.eligible.any(0)
        self.diff = self.means[:, 0] - self.means[:, 1]

    def raw(self, use):
        events = (self.counts * use[:, :, None, None]).sum((0, 1))
        mates = (self.counts * use[:, :, None, None] * self.mates[None, :, None, :]).sum((0, 1))
        return {"entries": events.sum(1).tolist(), "mates": mates.sum(1).astype(int).tolist()}

    def describe(self):
        n = int(self.support.sum())
        return {
            "birds": n,
            "social_units": int(self.groups[:, self.support].any(1).sum()),
            "strata": int(self.eligible.sum()),
            "dates_or_files": int(self.eligible.any(1).sum()),
            "raw": self.raw(self.partnered[None, :]),
            "paired": self.raw(self.eligible),
            "mate_fraction": self.means[self.support].mean(0).tolist() if n else None,
            "diff": float(self.diff[self.support].mean()) if n else None,
            "by_bird": [
                [int(k), int(self.eligible[:, k].sum()), *self.means[k].tolist()]
                for k in np.flatnonzero(self.support)
            ],
        }

    def shuffled(self, orders):
        # Each order assigns a roster member's partner list to the new position.
        a = self.mates[orders[:, :, None], orders[:, None, :]]
        eligible = (a.sum(2) > 0) & self.pairable.any(0)[None, :]
        delta = self.p[:, :, 0, :] - self.p[:, :, 1, :]
        gap = ratio(delta.sum(0), self.pairable.sum(0)[:, None])
        return np.einsum("dij,ij->d", a, gap), eligible.sum(1)

    def bootstrap(self, rng, draws, dates=True):
        if dates:
            n = len(self.p)
            w = rng.multinomial(n, np.ones(n) / n, size=draws)
            count = w @ self.eligible
            v = w @ ((self.per_day[:, :, 0] - self.per_day[:, :, 1]) * self.eligible)
            return ratio(v, count).sum(1), (count > 0).sum(1)
        n = len(self.groups)
        group_w = rng.multinomial(n, np.ones(n) / n, size=draws)
        weight = (group_w @ self.groups) * self.support
        return weight @ self.diff, weight.sum(1)
