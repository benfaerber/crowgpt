"""Cut a map of voices into groups that are each one piece."""

import numpy as np
from hexvoices import HexGrid

FEWEST_PEOPLE = 3
MOST_GROUPS = 10


class HexGraph:
    """Which hexagons may join: those within two steps, and the closest pair of any pieces left apart."""

    REACH = 2

    def __init__(self, cells, centres):
        self.count, self.centres = len(cells), centres
        dq = cells[:, None, 0] - cells[None, :, 0]
        dr = cells[:, None, 1] - cells[None, :, 1]
        steps = (np.abs(dq) + np.abs(dr) + np.abs(dq + dr)) // 2
        near = np.triu(steps <= self.REACH, 1)
        self.edges = {(int(a), int(b)) for a, b in zip(*np.nonzero(near))}
        self._join_pieces()

    def pieces(self):
        piece = np.arange(self.count)
        for a, b in self.edges:
            if piece[a] != piece[b]:
                piece[piece == piece[b]] = piece[a]
        return piece

    def _join_pieces(self):
        gap = self.centres[:, None] - self.centres[None]
        away = np.hypot(gap[..., 0], gap[..., 1])
        while True:
            piece = self.pieces()
            if len(np.unique(piece)) == 1:
                return
            apart = np.where(piece[:, None] != piece[None], away, np.inf)
            a, b = np.unravel_index(apart.argmin(), apart.shape)
            self.edges.add((int(min(a, b)), int(max(a, b))))


class Ward:
    """Neighbouring groups joined least loss first, with every stage remembered."""

    def __init__(self, means, weights, edges):
        self.count = len(weights)
        mean = [np.asarray(m, float) for m in means]
        weight = [float(w) for w in weights]
        near = [set() for _ in weights]
        for a, b in edges:
            near[a].add(b)
            near[b].add(a)

        def loss(a, b):
            gap = mean[a] - mean[b]
            return weight[a] * weight[b] / (weight[a] + weight[b]) * float(gap @ gap)

        cost = {pair: loss(*pair) for pair in sorted(edges)}
        self.joins = []
        while cost:
            a, b = min(cost, key=cost.get)
            self.joins.append((a, b))
            mean[a] = (weight[a] * mean[a] + weight[b] * mean[b]) / (weight[a] + weight[b])
            weight[a] += weight[b]
            for other in near[b]:
                cost.pop((min(b, other), max(b, other)), None)
                near[other].discard(b)
                if other != a:
                    near[other].add(a)
                    near[a].add(other)
            for other in near[a]:
                cost[min(a, other), max(a, other)] = loss(a, other)

    def cut(self, groups):
        label = np.arange(self.count)
        for a, b in self.joins[: max(0, self.count - groups)]:
            label[label == label[b]] = label[a]
        return np.unique(label, return_inverse=True)[1]


class Cut:
    """One set of voices, cut into any number of groups, and able to place a new hexagon."""

    def __init__(self, voices):
        self.base = np.nanmean(voices.values, 0)
        self.values = voices.values - self.base
        cells, place, people = np.unique(voices.cell, axis=0, return_inverse=True, return_counts=True)
        full = people >= FEWEST_PEOPLE
        self.cells, self.people = cells[full], people[full]
        grid = HexGrid()
        self.centres = np.array([grid.centre(tuple(c)) for c in self.cells])
        means = self._starting_averages(voices, place, len(cells), full)
        self.ward = Ward(means, self.people, HexGraph(self.cells, self.centres).edges)
        self.home = self.nearest(voices.centre)

    def _starting_averages(self, voices, place, count, full):
        return self._averages(place, count)[full]

    def _averages(self, label, count):
        have = np.isfinite(self.values)
        total = np.stack(
            [np.bincount(label, np.where(h, v, 0), count) for v, h in zip(self.values.T, have.T)], 1
        )
        seen = np.stack([np.bincount(label, h, count) for h in have.T], 1)
        return total / np.maximum(seen, 1)

    def nearest(self, centres):
        """The hexagon with enough people that lies closest to each of these."""
        found, seen = np.unique(centres, axis=0, return_inverse=True)
        gap = found[:, None] - self.centres[None]
        return np.hypot(gap[..., 0], gap[..., 1]).argmin(1)[seen]

    def labels(self, groups):
        return self.ward.cut(groups)

    def averages(self, groups):
        label = self.labels(groups)
        return self._averages(label[self.home], label.max() + 1)

    def predict(self, groups, centres):
        label = self.labels(groups)
        return self.base + self.averages(groups)[label[self.nearest(centres)]]


class DataDrawn:
    """Maps of one to ten groups, all read off the same sequence of joins."""

    LABEL, CUT = "groups", Cut

    def __init__(self, most=MOST_GROUPS):
        self.most = most

    @classmethod
    def name(cls, groups):
        return f"{groups} {cls.LABEL}"

    def predictions(self, fit, held):
        cut, where = self.CUT(fit), held.centre
        return {self.name(k): cut.predict(k, where) for k in range(1, self.most + 1)}
