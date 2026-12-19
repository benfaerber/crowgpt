"""Models that guess a place from measures, and how often they are right with each recordist weighing the same."""

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 348
DRAWS = 2000


class Guesser:
    """Logistic regression on standardised measures, every class weighing the same."""

    name = "logistic"

    def __init__(self):
        self.model = make_pipeline(
            SimpleImputer(strategy="median"),
            StandardScaler(),
            LogisticRegression(class_weight="balanced", max_iter=2000),
        )
        self.weighted = "logisticregression__sample_weight"

    def fit(self, x, y, weight=None):
        self.model.fit(x, y, **({} if weight is None else {self.weighted: weight}))
        return self

    def chances(self, x):
        return self.model.predict_proba(x)


class Boosted(Guesser):
    """Gradient boosting on the same measures, as a check that a line is enough."""

    name = "boosted"

    def __init__(self):
        self.model = make_pipeline(
            HistGradientBoostingClassifier(class_weight="balanced", max_iter=200, learning_rate=0.05, random_state=SEED)
        )
        self.weighted = "histgradientboostingclassifier__sample_weight"


class Folds:
    """Five folds with a recordist's rows all in one, the same folds for whatever rows are asked about."""

    def __init__(self, person, label, parts=5):
        self.parts = parts
        kept = label >= 0
        split = StratifiedGroupKFold(parts, shuffle=True, random_state=SEED)
        self.fold = {}
        for k, (_, test) in enumerate(split.split(label[kept, None], label[kept], person[kept])):
            self.fold |= {p: k for p in person[kept][test]}

    def of(self, person):
        return np.array([self.fold.get(p, -1) for p in person])

    def held_out(self, x, label, person, kind=Guesser, weight=None, also=()):
        """Each row's chances from the model that never saw its recordist, and the same for other row sets."""
        fold, classes = self.of(person), int(label.max()) + 1
        out = np.full((len(x), classes), np.nan)
        others = [np.full((len(rows), classes), np.nan) for rows, _ in also]
        for k in range(self.parts):
            train = (fold != k) & (fold >= 0) & (label >= 0)
            model = kind().fit(x[train], label[train], None if weight is None else weight[train])
            out[fold == k] = model.chances(x[fold == k])
            for filled, (rows, whose) in zip(others, also):
                mine = (self.of(whose) == k) & np.isfinite(rows).any(1)
                if mine.any():
                    filled[mine] = model.chances(rows[mine])
        return (out, *others) if also else out


class Scored:
    """Guesses against the truth, with intervals from resampling recordists."""

    def __init__(self, truth, person, classes):
        self.truth, self.classes = np.asarray(truth), classes
        self.people, self.who = np.unique(person, return_inverse=True)
        self.draws = np.random.default_rng(SEED).multinomial(
            len(self.people), np.full(len(self.people), 1 / len(self.people)), DRAWS
        ).astype(float)

    def balanced(self, guess, weight=None):
        """Share right in each class, averaged over classes; a recordist's rows share one vote per class."""
        return self._with_interval(*self.balanced_values(guess, weight))

    def ranked(self, score, positive=0, negative=1):
        """Chance that a recordist of one class scores higher than a recordist of the other."""
        return self._with_interval(*self.ranked_values(score, positive, negative))

    def gain(self, first, second):
        """One score less another, both from this object's own resamples so the pairing holds."""
        return self._with_interval(first[0] - second[0], first[1] - second[1])

    def balanced_values(self, guess, weight=None):
        weight = np.ones(len(guess)) if weight is None else weight
        right = (np.asarray(guess) == self.truth) * weight
        recall, present = [], []
        for c in range(len(self.classes)):
            mine = self.truth == c
            total = np.bincount(self.who[mine], weight[mine], len(self.people))
            hits = np.bincount(self.who[mine], right[mine], len(self.people))
            present.append(total > 0)
            recall.append(np.where(total > 0, hits / np.maximum(total, 1e-12), 0.0))
        recall, present = np.array(recall).T, np.array(present, float).T

        def value(w):
            return ((w @ recall) / np.maximum(w @ present, 1e-12)).mean(-1)

        return value(np.ones(len(self.people))), value(self.draws)

    def ranked_values(self, score, positive=0, negative=1):
        units = []
        for c in (positive, negative):
            mine = self.truth == c
            seen = np.bincount(self.who[mine], minlength=len(self.people))
            mean = np.bincount(self.who[mine], score[mine], len(self.people)) / np.maximum(seen, 1)
            units.append((np.flatnonzero(seen), mean[seen > 0]))
        (up, high), (down, low) = units
        order = np.argsort(np.concatenate([low, high]), kind="stable")
        is_low = order < len(low)
        owner = np.concatenate([down, up])[order]
        values = np.concatenate([low, high])[order]

        def value(w):
            mass = w[..., owner]
            below = np.cumsum(mass * is_low, -1)
            ties = self._ties(values, mass * is_low)
            wins = (mass * ~is_low * (below - ties / 2)).sum(-1)
            return wins / ((mass * is_low).sum(-1) * (mass * ~is_low).sum(-1))

        with np.errstate(invalid="ignore", divide="ignore"):
            return value(np.ones(len(self.people))), value(self.draws)

    @staticmethod
    def _ties(values, low_mass):
        """For each row, the low-class mass sharing its exact score: those pairs count half."""
        _, group = np.unique(values, return_inverse=True)
        shared = np.zeros(low_mass.shape[:-1] + (group.max() + 1,))
        np.add.at(shared.reshape(-1, shared.shape[-1]), (slice(None), group), low_mass.reshape(-1, low_mass.shape[-1]))
        return shared[..., group]

    @staticmethod
    def _with_interval(value, draws):
        low, high = np.nanpercentile(draws, [2.5, 97.5])
        return [round(float(v), 3) for v in (value, low, high)]


class PerRecordist:
    """A recordist's rows in one class folded into one row: their chances averaged on the log scale."""

    def __init__(self, chances, truth, person):
        have = np.isfinite(chances).all(1)
        keys = sorted({(p, int(t)) for p, t in zip(person[have], truth[have])})
        index = {key: k for k, key in enumerate(keys)}
        rows = np.array([index[p, int(t)] for p, t in zip(person[have], truth[have])])
        logs = np.log(np.clip(chances[have], 1e-9, 1))
        total = np.stack([np.bincount(rows, logs[:, c], len(keys)) for c in range(chances.shape[1])], 1)
        mean = total / np.bincount(rows, minlength=len(keys))[:, None]
        self.chances = np.exp(mean) / np.exp(mean).sum(1, keepdims=True)
        self.person = np.array([p for p, _ in keys])
        self.truth = np.array([t for _, t in keys])


class Levels:
    """The same held-out chances scored for one recording and for one recordist."""

    def __init__(self, chances, truth, person, classes):
        self.chances, self.truth, self.person, self.classes = chances, truth, person, classes
        self.folded = PerRecordist(chances, truth, person)

    def report(self):
        one = Scored(self.truth, self.person, self.classes)
        many = Scored(self.folded.truth, self.folded.person, self.classes)
        out = {
            "one_recording": one.balanced(self.chances.argmax(1)),
            "one_recordist": many.balanced(self.folded.chances.argmax(1)),
        }
        if len(self.classes) == 2:
            out["first_class_recordist_scores_higher"] = one.ranked(self.chances[:, 0])
        return out

    def by_class(self):
        """Share of each class's recordists guessed right, one recordist one vote."""
        guess = self.folded.chances.argmax(1)
        return {
            name: round(float((guess[self.folded.truth == c] == c).mean()), 3)
            for c, name in enumerate(self.classes)
        }
