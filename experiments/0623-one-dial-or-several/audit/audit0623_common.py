"""The audit's own view of 0623: the rows, the six regions written again, and my own folds, dials, models and scoring.

Shares no code with `dials.py`, 0348's `guessing.py` or `regionset.py`. `Rows` is the earlier audit's cache of what
0349's `Heard` loads, kept as plain arrays.
"""

import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import numpy as np  # noqa: E402
from scipy.linalg import eigh  # noqa: E402
from scipy.stats import rankdata  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
ROOT = STUDY.parents[1]
PARENT = STUDY.parent / "0349-fingerprint-regions"
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
sys.path.insert(0, str(PARENT / "audit"))

from audit0349_common import Rows  # noqa: E402,F401

SIX = ("California", "Interior West", "Pacific Northwest", "Midwest", "South", "Northeast")
THREE = ("California", "Interior West", "East")
FOUR = ("California", "Interior West", "Pacific Northwest", "East")
CAL, INT, PNW, MID, SOU, NEA = range(6)


class Regions:
    """The six regions from the description of their lines, and the poolings 0623 uses."""

    def __init__(self, lat, lng):
        california = ((lat < 42) & (lng < -120)) | ((lat < 36) & (lng < -114.5))
        coast = ~california & (lat >= 42) & (lng < -121)
        interior = ~california & ~coast & (lng < -102)
        east = lng >= -102
        south = east & (lat < 37)
        midwest = east & ~south & (lng < -83)
        northeast = east & ~south & ~midwest
        self.six = np.select([california, interior, coast, midwest, south, northeast], list(range(6)), -1)
        self.three = np.select([california, interior, east], [0, 1, 2], -1)
        self.four = np.select([california, interior, coast, east], [0, 1, 2, 3], -1)


class Deal:
    """Recordists dealt into folds, each region's recordists spread evenly; nobody's rows in two folds."""

    def __init__(self, person, label, parts=5, seed=0):
        rng = np.random.default_rng(seed)
        people, who = np.unique(person, return_inverse=True)
        kept = label >= 0
        tally = np.zeros((len(people), int(label.max()) + 1))
        np.add.at(tally, (who[kept], label[kept]), 1)
        home, fold = tally.argmax(1), np.zeros(len(people), int)
        for c in range(tally.shape[1]):
            mine = np.flatnonzero(home == c)
            fold[rng.permutation(mine)] = (np.arange(len(mine)) + rng.integers(parts)) % parts
        self.of, self.parts, self.kept = fold[who], parts, kept

    def __iter__(self):
        for k in range(self.parts):
            yield self.kept & (self.of != k), self.kept & (self.of == k)


class Ground:
    """Pieces of the map held out whole, with everyone who recorded in them. A piece is a block of degrees, or a state."""

    def __init__(self, piece, person, label, parts=5, seed=0):
        rng = np.random.default_rng(seed)
        names, which = np.unique(piece, return_inverse=True)
        kept = label >= 0
        tally = np.zeros((len(names), int(label.max()) + 1))
        np.add.at(tally, (which[kept], label[kept]), 1)
        home, fold = tally.argmax(1), np.zeros(len(names), int)
        for c in range(tally.shape[1]):
            mine = np.flatnonzero(home == c)
            order = mine[np.argsort(-tally[mine, c] + rng.random(len(mine)))]
            fold[order] = (np.arange(len(mine)) + rng.integers(parts)) % parts
        self.of, self.parts, self.kept, self.person, self.pieces = fold[which], parts, kept, person, len(names)

    @classmethod
    def blocks(cls, lat, lng, person, label, high=2.0, wide=2.5, parts=5, seed=0):
        piece = np.floor(lat / high).astype(int) * 1000 + np.floor(lng / wide).astype(int)
        return cls(piece, person, label, parts, seed)

    @classmethod
    def each(cls, piece, person, label):
        """Every piece its own fold."""
        found = cls(piece, person, label)
        names, which = np.unique(piece, return_inverse=True)
        found.of, found.parts = which, len(names)
        return found

    def __iter__(self):
        for k in range(self.parts):
            test = self.of == k
            if (test & self.kept).any():
                yield self.kept & ~test & ~np.isin(self.person, self.person[test]), self.kept & test


class Front:
    """A fingerprint cut to its strongest directions and standardised, from the training rows alone."""

    def __init__(self, directions=64):
        self.directions = directions

    def fit(self, x):
        x = np.asarray(x, "f8")
        self.mean = x.mean(0)
        if self.directions and self.directions < x.shape[1]:
            centred = x - self.mean
            size, turn = np.linalg.eigh(centred.T @ centred / (len(x) - 1))
            self.turn = np.ascontiguousarray(turn[:, ::-1][:, : self.directions])
        else:
            self.turn = np.eye(x.shape[1])
        cut = (x - self.mean) @ self.turn
        self.scale = cut.std(0) + 1e-12
        return self

    def __call__(self, x):
        return (np.asarray(x, "f8") - self.mean) @ self.turn / self.scale


class Fisher:
    """Directions that pull class averages furthest apart against the spread inside classes, strongest first.

    My own solve, as a generalised eigenproblem. `weigh` says whether each class counts once or by its rows.
    """

    def __init__(self, z, label, ridge=1e-3, weigh="classes"):
        classes = np.unique(label)
        means = np.array([z[label == c].mean(0) for c in classes])
        inside = z - means[np.searchsorted(classes, label)]
        self.within = inside.T @ inside / (len(z) - len(classes)) + ridge * np.eye(z.shape[1])
        share = np.ones(len(classes)) if weigh == "classes" else np.array([(label == c).sum() for c in classes], float)
        share = share / share.sum()
        self.centre = share @ means
        gap = means - self.centre
        size, turn = eigh((gap * share[:, None]).T @ gap, self.within)
        self.dials = np.ascontiguousarray(turn[:, ::-1][:, : len(classes) - 1])
        self.strength = size[::-1][: len(classes) - 1]

    def scores(self, z):
        return (z - self.centre) @ self.dials

    def rounded(self, z):
        """Every direction, with the spread inside classes made round."""
        size, turn = np.linalg.eigh(self.within)
        return (z - self.centre) @ (turn / np.sqrt(size))


class Reader:
    """Class-balanced multinomial logistic regression on the columns it is given."""

    def __init__(self):
        self.model = LogisticRegression(class_weight="balanced", max_iter=3000)

    def fit(self, x, y):
        self.model.fit(x, y)
        return self

    def chances(self, x):
        return self.model.predict_proba(x)


class Judge:
    """Balanced accuracy over any number of classes, a recordist one vote in each class they recorded in.

    Intervals from drawing recordists again; two sets of guesses compared over the same draws.
    """

    def __init__(self, truth, person, classes, draws=1000, seed=7):
        self.truth, self.classes = np.asarray(truth), len(classes)
        self.people, self.who = np.unique(person, return_inverse=True)
        self.weights = np.random.default_rng(seed).multinomial(
            len(self.people), np.full(len(self.people), 1 / len(self.people)), draws
        ).astype(float)
        self.seen = self._table(np.ones(len(self.truth)))

    def _table(self, value):
        out = np.zeros((len(self.people), self.classes))
        np.add.at(out, (self.who, self.truth), value)
        return out

    def _recall(self, guess):
        hits = self._table((np.asarray(guess) == self.truth).astype(float))
        return np.where(self.seen > 0, hits / np.maximum(self.seen, 1), 0.0), (self.seen > 0).astype(float)

    def values(self, guess):
        recall, present = self._recall(guess)

        def value(w):
            return ((w @ recall) / np.maximum(w @ present, 1e-12)).mean(-1)

        return float(value(np.ones(len(self.people)))), value(self.weights)

    def by_class(self, guess):
        recall, present = self._recall(guess)
        return [round(float(v), 3) for v in recall.sum(0) / present.sum(0)]

    @staticmethod
    def interval(value, draws):
        low, high = np.nanpercentile(draws, [2.5, 97.5])
        return [round(float(v), 3) for v in (value, low, high)]

    def balanced(self, guess):
        return self.interval(*self.values(guess))

    def gain(self, guess, base):
        (a, many_a), (b, many_b) = self.values(guess), self.values(base)
        return self.interval(a - b, many_a - many_b)

    def ranked(self, score, inside):
        """Chance that a recordist of the class scores higher on it than a recordist from elsewhere."""
        inside = np.asarray(inside, bool)
        means = []
        for mine in (inside, ~inside):
            count = np.bincount(self.who[mine], minlength=len(self.people))
            total = np.bincount(self.who[mine], score[mine], len(self.people))
            means.append(total[count > 0] / count[count > 0])
        high, low = means
        rank = rankdata(np.concatenate([high, low]))[: len(high)]
        return round(float((rank.sum() - len(high) * (len(high) + 1) / 2) / (len(high) * len(low))), 3)


class Dealt:
    """Labels handed to recordists at random, a recordist's rows keeping one label."""

    def __init__(self, person, label, seed=0):
        rng = np.random.default_rng(seed)
        kept = label >= 0
        people, who = np.unique(person, return_inverse=True)
        tally = np.zeros((len(people), int(label.max()) + 1))
        np.add.at(tally, (who[kept], label[kept]), 1)
        has = tally.sum(1) > 0
        home = tally.argmax(1)
        home[has] = rng.permutation(home[has])
        self.label = np.where(kept, home[who], -1)


def kilometres(lat1, lng1, lat2, lng2):
    a, b, c, d = (np.radians(v) for v in (lat1, lng1, lat2, lng2))
    h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def rounded(found, places=3):
    if isinstance(found, dict):
        return {k: rounded(v, places) for k, v in found.items()}
    if isinstance(found, (list, tuple)):
        return [rounded(v, places) for v in found]
    if isinstance(found, (float, np.floating)):
        return round(float(found), places)
    if isinstance(found, np.integer):
        return int(found)
    return found


class Reported:
    """An attack's steps run one after another, each a stage of a `crowgpt.progress.Run`, the answers written as they come."""

    def __init__(self, title, out):
        self.title, self.out = title, out

    def run(self, attack, names):
        import json

        sys.path.insert(0, str(ROOT / "crowgpt" / "src"))
        from crowgpt.progress import Run

        run = Run(self.title, list(names))
        results = json.loads(self.out.read_text()) if self.out.exists() else {}
        for name in names:
            with run.stage(name):
                results[name] = rounded(getattr(attack, name)())
            print(name, json.dumps(results[name], indent=1), flush=True)
            self.out.write_text(json.dumps(results, indent=1) + "\n")
        return results
