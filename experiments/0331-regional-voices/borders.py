"""How settled the borders of a cut are when the people are drawn again."""

import numpy as np
from cuts import Cut
from scipy.optimize import linear_sum_assignment


class Borders:
    DRAWS = 500

    def __init__(self, voices, groups, seed=331, tick=None, cut=Cut):
        self.cut = cut(voices)
        self.labels = self.cut.labels(groups)
        rng = np.random.default_rng(seed)
        index = {tuple(c): i for i, c in enumerate(self.cut.cells)}
        kept, seen = np.zeros(len(self.labels)), np.zeros(len(self.labels))
        self.alike = []
        for _ in range(self.DRAWS):
            again = cut(voices.drawn_again(rng))
            theirs = again.labels(groups)
            mine, other = np.array(
                [(index[tuple(c)], j) for j, c in enumerate(again.cells) if tuple(c) in index]
            ).T
            people = self.cut.people[mine]
            match = self._match(self.labels[mine], theirs[other], people, groups)
            same = match[theirs[other]] == self.labels[mine]
            kept[mine] += same
            seen[mine] += 1
            self.alike.append(float(np.average(same, weights=people)))
            if tick:
                tick()
        self.settled = kept / np.maximum(seen, 1)

    @staticmethod
    def _match(mine, theirs, weight, groups):
        overlap = np.zeros((groups, groups))
        np.add.at(overlap, (theirs, mine), weight)
        rows, columns = linear_sum_assignment(-overlap)
        match = np.full(groups, -1)
        match[rows] = columns
        return match
