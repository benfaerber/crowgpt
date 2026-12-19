"""Place read off a fingerprint through a set number of dials, and where regions sit among each other."""

import sys
from pathlib import Path

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0349-fingerprint-regions"))

from fingerprints import DIRECTIONS, SEED  # noqa: E402  isort: skip

from guessing import Folds, Scored  # noqa: E402

RIDGE = 1e-3
HALVINGS = 20
DRAWS = 300


class Front:
    """A fingerprint cut to its strongest directions and standardised."""

    def __init__(self):
        self.model = make_pipeline(PCA(DIRECTIONS, random_state=SEED), StandardScaler())

    def fit(self, x):
        self.model.fit(x)
        return self

    def __call__(self, x):
        return self.model.transform(x)


class Cleaned(Front):
    """The same, less what a straight line says of it from columns that describe the recording and not the call."""

    known = 0

    def __init__(self):
        super().__init__()
        about = ColumnTransformer(
            [
                ("conditions", "passthrough", slice(0, self.conditions)),
                ("gaps", PCA(DIRECTIONS // 2, random_state=SEED), slice(self.conditions, self.known)),
            ]
        )
        self.line = make_pipeline(about, StandardScaler(), LinearRegression())

    @classmethod
    def knowing(cls, conditions, known):
        return type("Cleaned", (cls,), {"conditions": conditions, "known": known})

    def fit(self, x):
        self.model.fit(x[:, self.known :])
        self.line.fit(x[:, : self.known], self.model.transform(x[:, self.known :]))
        return self

    def __call__(self, x):
        return self.model.transform(x[:, self.known :]) - self.line.predict(x[:, : self.known])


class Axes:
    """The directions along which region averages differ, strongest first, once the spread inside regions is made round."""

    def __init__(self, z, label):
        classes = np.unique(label)
        means = np.array([z[label == c].mean(0) for c in classes])
        inside = z - means[np.searchsorted(classes, label)]
        cover = inside.T @ inside / (len(z) - len(classes)) + RIDGE * np.eye(z.shape[1])
        size, turn = np.linalg.eigh(cover)
        self.round = turn / np.sqrt(size)
        self.centre = means.mean(0)
        self.dials = np.linalg.svd((means - self.centre) @ self.round, full_matrices=False)[2][: len(classes) - 1]

    def rounded(self, z):
        return (z - self.centre) @ self.round

    def scores(self, z):
        return self.rounded(z) @ self.dials.T


class Ladder:
    """One fold's models: the same dials read one more at a time, and every direction at once beside them."""

    def __init__(self, front):
        self.front = front()

    @staticmethod
    def _line():
        return LogisticRegression(class_weight="balanced", max_iter=2000)

    def fit(self, x, label):
        z = self.front.fit(x)(x)
        self.axes = Axes(z, label)
        scores = self.axes.scores(z)
        self.lines = [self._line().fit(scores[:, :r], label) for r in range(1, scores.shape[1] + 1)]
        self.plain = self._line().fit(z, label)
        return self

    def chances(self, x):
        z = self.front(x)
        scores = self.axes.scores(z)
        return [line.predict_proba(scores[:, :r]) for r, line in enumerate(self.lines, 1)] + [self.plain.predict_proba(z)]


class Contest:
    """Regions guessed through one dial, then two, and so on, each recording by models that never saw its recordist."""

    def __init__(self, person, label, classes, front=Front):
        self.person, self.label, self.classes, self.front = person, np.asarray(label), list(classes), front
        self.kept = self.label >= 0
        self.fold = Folds(person, self.label).of(person)
        self.scored = Scored(self.label[self.kept], person[self.kept], self.classes)

    def chances(self, x):
        """Held-out chances for one dial up to all of them, then for every direction at once."""
        wide = len(self.classes)
        out = [np.full((len(x), wide), np.nan) for _ in range(wide)]
        for k in range(int(self.fold.max()) + 1):
            train, test = self.kept & (self.fold != k), self.kept & (self.fold == k)
            found = Ladder(self.front).fit(x[train], self.label[train]).chances(x[test])
            for filled, values in zip(out, found):
                filled[test] = values
        return [c[self.kept] for c in out]

    def told_apart(self, chances):
        """For each region, the chance one of its recordists scores higher on it than a recordist from elsewhere."""
        truth, person = self.label[self.kept], self.person[self.kept]
        return {
            name: Scored((truth != c).astype(int), person, [name, "elsewhere"]).ranked(chances[:, c])
            for c, name in enumerate(self.classes)
        }

    def report(self, x):
        *dials, plain = self.chances(x)
        scored = self.scored
        self.values = values = [scored.balanced_values(c.argmax(1)) for c in dials]
        out = {f"dials_{r}": scored._with_interval(*v) for r, v in enumerate(values, 1)}
        out["every_direction"] = scored.balanced(plain.argmax(1))
        out["two_over_one"] = scored.gain(values[1], values[0])
        out["all_over_one"] = scored.gain(values[-1], values[0])
        out["told_from_the_rest"] = {
            f"dials_{r}": self.told_apart(c) for r, c in enumerate(dials, 1) if r in (1, 2, len(dials))
        }
        return out


class Distances:
    """Squared distances between region averages, each from two halves of the recordists so noise is not counted as distance."""

    def __init__(self, x, person, label, classes, front=Front):
        kept = np.asarray(label) >= 0
        label, self.classes = np.asarray(label)[kept], list(classes)
        z = front().fit(x[kept])(x[kept])
        z = Axes(z, label).rounded(z)
        people, who = np.unique(person[kept], return_inverse=True)
        wide = len(self.classes)
        self.total = np.zeros((len(people), wide, z.shape[1]))
        np.add.at(self.total, (who, label), z)
        self.total = self.total.reshape(len(people), -1)
        self.count = np.zeros((len(people), wide))
        np.add.at(self.count, (who, label), 1)
        rng = np.random.default_rng(SEED)
        self.halves = rng.random((HALVINGS, len(people))) < 0.5
        self.draws = rng.multinomial(len(people), np.full(len(people), 1 / len(people)), DRAWS).astype(float)

    def _means(self, weight):
        total = (weight @ self.total).reshape(len(self.classes), -1)
        return total / np.maximum(weight @ self.count, 1e-12)[:, None]

    def squared(self, weight=None):
        weight = np.ones(len(self.count)) if weight is None else weight
        out = np.zeros((len(self.classes),) * 2)
        for half in self.halves:
            one, other = self._means(weight * half), self._means(weight * ~half)
            out += ((one[:, None] - one[None]) * (other[:, None] - other[None])).sum(-1)
        return out / len(self.halves)

    def resampled(self):
        return np.array([self.squared(w) for w in self.draws])

    def spread_by_dial(self):
        """Share of the squared distance between regions that lies along the first dial, the second, and so on."""
        apart = self.squared()
        centre = np.eye(len(apart)) - 1 / len(apart)
        size = np.sort(np.linalg.eigvalsh(-0.5 * centre @ apart @ centre))[::-1][: len(apart) - 1]
        return [round(float(s), 3) for s in size / size.sum()]


class Between:
    """Where a middle region falls between two ends: how far along their line, and how far off it."""

    def __init__(self, distances, start, end, middle):
        self.distances = distances
        self.start, self.end, self.middle = (distances.classes.index(n) for n in (start, end, middle))

    def _place(self, apart):
        line = apart[..., self.start, self.end]
        near = apart[..., self.middle, self.start]
        along = (near + line - apart[..., self.middle, self.end]) / (2 * line)
        return along, near / line - along**2

    def report(self):
        along, off = self._place(self.distances.squared())
        along_draws, off_draws = self._place(self.distances.resampled())

        def interval(value, draws):
            return [round(float(v), 3) for v in (value, *np.nanpercentile(draws, [2.5, 97.5]))]

        return {
            "along_the_line": interval(along, along_draws),
            "off_the_line_squared": interval(off, off_draws),
            "off_the_line": round(float(np.sqrt(max(off, 0))), 3),
        }
