"""Hold constant the active birds and their call counts within each block."""

import itertools
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "0340-social-timing"))
import numpy as np
from rooks import SECOND, score

SOCIAL = re.compile(
    r"nest|begg|bouin|b[eé]b[eé]|groom|beak|touch|moun[t]|propos|fight|court|mating|feed|copul",
    re.IGNORECASE,
)


def accept(mark, mode):
    if mode == "all_named":
        return mark.name not in ("Ignore", "Pls", "Inc")
    if not mark.call:
        return False
    if mode == "no_note":
        return not mark.event and not mark.comment
    if mode == "not_social":
        return not (
            re.search("c[A-Z]|n[A-Z]{2}", mark.event) or SOCIAL.search(mark.event + mark.comment)
        )
    if mode == "alone":
        return bool(re.match(r"^a[pgn]", mark.event)) and accept(mark, "not_social")
    return True


def blocks(group, files, width, shift, mode):
    """Use only bins covered through their right edge, with file origin at zero."""
    index = {name: i for i, name in enumerate(group.names)}
    for key, events in sorted(files.items()):
        bins = defaultdict(list)
        last = max(m.end for m in events)
        for m in events:
            k = (m.start - shift) // width
            left = k * width + shift
            if left >= 0 and left + width <= last:
                bins[k].append(m)
        for k, marks in bins.items():
            if mode == "two" and (any(not m.call for m in marks) or len({m.name for m in marks}) != 2):
                continue
            if mode == "no_barrier" and any(not m.call for m in marks):
                continue
            bird_times = defaultdict(list)
            for m in marks:
                if accept(m, mode):
                    bird_times[index[m.name]].append(m.start - k * width - shift)
            yield key[:8], bird_times


@dataclass
class Windows:
    """One entry per opportunity. Calls of the same bird in one block share a phase."""

    width: int
    n: np.ndarray
    edge: np.ndarray
    t: np.ndarray
    u: np.ndarray
    left: np.ndarray
    right: np.ndarray
    date: np.ndarray

    @classmethod
    def build(cls, group, files, seconds=5, offset=0, mode="all"):
        width = int(seconds * SECOND)
        n = np.zeros(group.size, dtype=np.int64)
        rows = []
        phases = 0
        for date, times in blocks(group, files, width, int(offset * SECOND), mode):
            for i, starts in times.items():
                n[i] += len(starts)
            if len(times) < 2:
                continue
            keys = {k: phases + h for h, k in enumerate(times)}
            phases += len(times)
            for i, j in itertools.combinations(sorted(times), 2):
                for t, u in itertools.product(times[i], times[j]):
                    rows.append((i * group.size + j, t, u, keys[i], keys[j], int(date)))
        parts = np.asarray(rows, dtype=np.int64).reshape(-1, 6).T
        return cls(width, n, *parts)

    @property
    def expected(self):
        return 1 - (1 - SECOND / self.width) ** 2

    @property
    def close(self):
        return np.abs(self.t - self.u) <= SECOND

    def count(self, data):
        """Sum a vector or a batch of vectors by unordered pair of callers."""
        n = len(self.n)
        a = np.asarray(data)
        offsets = n * n * np.arange(a.size // max(1, len(self.edge)))[:, None]
        if a.size == 0:
            return np.zeros((*a.shape[:-1], n, n))
        out = np.bincount(
            (self.edge + offsets).ravel(), weights=a.ravel(), minlength=n * n * len(offsets)
        )
        out = out.reshape(*a.shape[:-1], n, n)
        return out + out.swapaxes(-2, -1)

    def excess(self, close):
        scale = np.sqrt(np.maximum(np.outer(self.n, self.n), 1))
        return self.count(np.asarray(close, float) - self.expected) / scale

    def unique(self):
        """Vote once in each pair and bin if any calls are close."""
        key, first = np.unique(np.stack([self.left, self.right], axis=1), axis=0, return_index=True)
        assert len(key) == len(first)
        return np.sort(first)

    def hits(self, close):
        return np.logical_or.reduceat(close, self.unique(), axis=-1)

    def rotations(self, group, rng, draws=9999, batch=128):
        phases = int(max(self.left.max(), self.right.max())) + 1
        first = self.unique()
        pair = np.zeros(group.size * group.size, dtype=bool)
        for i, j, _, _ in group.comparisons():
            pair[group.size * i + j] = True
        mate = pair[self.edge]
        is_mate = mate[first]
        out = []
        for a in range(0, draws, batch):
            b = min(batch, draws - a)
            delta = rng.uniform(0, self.width, (b, phases))
            left = np.remainder(self.t + delta[:, self.left], self.width)
            right = np.remainder(self.u + delta[:, self.right], self.width)
            close = np.abs(left - right) <= SECOND
            any_hit = np.logical_or.reduceat(close, first, axis=1)
            out.append(
                np.stack(
                    [
                        score(group, self.excess(close)),
                        close[:, mate].sum(1),
                        close[:, ~mate].sum(1),
                        any_hit[:, is_mate].sum(1),
                        any_hit[:, ~is_mate].sum(1),
                    ]
                )
            )
        return np.hstack(out)


def observed(group, w):
    indicator = np.zeros((group.size, group.size), dtype=bool)
    for i, j, _, _ in group.comparisons():
        indicator[i, j] = True
    pair = indicator.ravel()[w.edge]
    linked = pair[w.unique()]
    hits = w.hits(w.close)
    return (
        np.array(
            [
                score(group, w.excess(w.close)),
                w.close[pair].sum(),
                w.close[~pair].sum(),
                hits[linked].sum(),
                hits[~linked].sum(),
            ]
        ),
        pair,
        linked,
    )
