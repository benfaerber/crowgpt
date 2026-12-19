"""The audit's own folds, model and scoring. Shares no code with 0348's `guessing.py`."""

from collections import defaultdict

import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

WEST, EAST = 0, 1


def labels(side):
    return np.where(side == "West", WEST, np.where(side == "East", EAST, -1))


class Reader:
    """64 directions of the fingerprint, standardised, into a class-balanced logistic regression."""

    def __init__(self, directions=64, seed=0):
        steps = [StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=3000)]
        if directions:
            steps.insert(0, PCA(directions, random_state=seed))
        self.model = make_pipeline(*steps)

    def fit(self, x, y):
        self.model.fit(x, y)
        return self

    def west(self, x):
        return self.model.predict_proba(x)[:, list(self.model.classes_).index(WEST)]


class Splits:
    """Groups dealt into folds, each class of group spread evenly; nobody's rows in two folds."""

    def __init__(self, group, label, parts=5, seed=0):
        rng = np.random.default_rng(seed)
        votes = defaultdict(list)
        for g, y in zip(group, label):
            votes[g].append(y)
        self.fold = {}
        for wanted in (WEST, EAST):
            mine = sorted(g for g, v in votes.items() if (np.mean(v) < 0.5) == (wanted == WEST))
            for n, k in enumerate(rng.permutation(len(mine))):
                self.fold[mine[k]] = n % parts
        self.parts = parts
        self.of = np.array([self.fold[g] for g in group])

    def held_out(self, x, y, make=Reader, also=None):
        """Chance of West for each row from the model that saw nobody in its fold."""
        out = np.full(len(y), np.nan)
        extra = None if also is None else np.full(len(also), np.nan)
        for k in range(self.parts):
            test = self.of == k
            model = make().fit(x[~test], y[~test])
            out[test] = model.west(x[test])
            if also is not None:
                extra[test] = model.west(also[test])
        return out if also is None else (out, extra)


class Judge:
    """Balanced accuracy and ranking with every recordist weighing the same, intervals from drawing recordists again."""

    def __init__(self, truth, person, draws=1000, seed=7):
        self.truth, self.person = np.asarray(truth), np.asarray(person)
        self.names = sorted(set(self.person))
        self.rng, self.draws = np.random.default_rng(seed), draws
        self.rows = {c: defaultdict(list) for c in (WEST, EAST)}
        for i, (t, p) in enumerate(zip(self.truth, self.person)):
            self.rows[int(t)][p].append(i)

    def _per_person(self, values, c):
        return {p: float(np.mean(values[rows])) for p, rows in self.rows[c].items()}

    def balanced(self, west_chance, cut=0.5):
        guess = np.where(west_chance > cut, WEST, EAST)
        right = (guess == self.truth).astype(float)
        parts = [self._per_person(right, c) for c in (WEST, EAST)]
        return self._with_interval(parts, lambda a, b: (np.mean(a) + np.mean(b)) / 2)

    def ranked(self, west_chance):
        parts = [self._per_person(west_chance, c) for c in (WEST, EAST)]
        return self._with_interval(parts, self._wins)

    @staticmethod
    def _wins(west, east):
        west, east = np.asarray(west), np.sort(east)
        below = np.searchsorted(east, west, "left")
        ties = np.searchsorted(east, west, "right") - below
        return float((below + ties / 2).sum() / (len(west) * len(east)))

    def _with_interval(self, parts, score):
        value = score(*[list(p.values()) for p in parts])
        found = []
        for _ in range(self.draws):
            again = self.rng.choice(len(self.names), len(self.names))
            count = np.bincount(again, minlength=len(self.names))
            drawn = [
                np.repeat([p.get(n, np.nan) for n in self.names], count) for p in parts
            ]
            drawn = [d[np.isfinite(d)] for d in drawn]
            if all(len(d) for d in drawn):
                found.append(score(*drawn))
        low, high = np.percentile(found, [2.5, 97.5])
        return [round(float(v), 3) for v in (value, low, high)]

    def recall(self, west_chance):
        guess = np.where(west_chance > 0.5, WEST, EAST)
        right = (guess == self.truth).astype(float)
        return [round(float(np.mean(list(self._per_person(right, c).values()))), 3) for c in (WEST, EAST)]
