"""Attack 1: is the gain from one dial to five real, or made by how the dials are built, dealt or scored?

The author's `Contest` once on the author's folds, to see that results.json is what the code gives. Then everything
again with my own folds, dials, reader and scoring, and "one dial" built other ways: the single direction that is best
for the six-way guess itself, any reading of one dial and not only a straight one, and the dial the Accents page shows.
"""

import sys

import numpy as np
from audit0623_common import FOUR, HERE, SIX, STUDY, Deal, Dealt, Fisher, Front, Ground, Judge, Reader, Regions, Reported, Rows, kilometres
from scipy.optimize import minimize
from scipy.special import log_softmax, softmax
from sklearn.ensemble import HistGradientBoostingClassifier

SEEDS = 6


class Boosted:
    """Any reading of the columns it is given, not only a straight one."""

    def __init__(self):
        self.model = HistGradientBoostingClassifier(
            class_weight="balanced", max_iter=150, learning_rate=0.05, max_depth=3, random_state=0
        )

    def fit(self, x, y):
        self.model.fit(x, y)
        return self

    def chances(self, x):
        return self.model.predict_proba(x)


class Through:
    """Fisher's dials, the first few of them, and a reader on those alone."""

    def __init__(self, dials, ridge=1e-3, weigh="classes", reader=Reader):
        self.dials, self.ridge, self.weigh, self.reader = dials, ridge, weigh, reader()

    def fit(self, z, y):
        self.fisher = Fisher(z, y, self.ridge, self.weigh)
        self.reader.fit(self.fisher.scores(z)[:, : self.dials], y)
        return self

    def chances(self, z):
        return self.reader.chances(self.fisher.scores(z)[:, : self.dials])


class Plain:
    def fit(self, z, y):
        self.reader = Reader().fit(z, y)
        return self

    def chances(self, z):
        return self.reader.chances(z)


class Rank:
    """The directions that are best for the guess itself: a class-balanced multinomial logistic regression whose weights have a set rank.

    Started from Fisher's dials and from random directions, the lowest loss kept. With `reader`, the directions found
    are read again by that reader, so one dial may be read in any shape.
    """

    def __init__(self, rank, reader=None, starts=4, penalty=1e-4, seed=0):
        self.rank, self.starts, self.penalty, self.seed = rank, starts, penalty, seed
        self.reader = reader() if reader else None

    def _unpack(self, theta):
        d, r, c = self.shape
        return theta[: d * r].reshape(d, r), theta[d * r : d * r + r * c].reshape(r, c), theta[d * r + r * c :]

    def _loss(self, theta, z, hot, weight):
        turn, read, base = self._unpack(theta)
        along = z @ turn
        logits = along @ read + base
        loss = -(weight * (log_softmax(logits, 1) * hot).sum(1)).sum() + self.penalty / 2 * ((turn**2).sum() + (read**2).sum())
        pull = (softmax(logits, 1) - hot) * weight[:, None]
        grad = np.concatenate(
            [(z.T @ (pull @ read.T) + self.penalty * turn).ravel(), (along.T @ pull + self.penalty * read).ravel(), pull.sum(0)]
        )
        return loss, grad

    def fit(self, z, y):
        self.fisher = fisher = Fisher(z, y)
        z = fisher.rounded(z)
        classes = int(y.max()) + 1
        self.shape = (z.shape[1], self.rank, classes)
        hot = np.eye(classes)[y]
        weight = 1 / (classes * np.bincount(y, minlength=classes)[y])
        size, turn = np.linalg.eigh(fisher.within)
        first = (np.sqrt(size)[:, None] * turn.T) @ fisher.dials[:, : self.rank]
        rng, best = np.random.default_rng(self.seed), None
        for start in range(self.starts):
            begin = first if start == 0 else rng.normal(size=first.shape) / np.sqrt(len(first))
            theta = np.concatenate([begin.ravel(), rng.normal(size=self.rank * classes) * 0.1, np.zeros(classes)])
            found = minimize(self._loss, theta, (z, hot, weight), "L-BFGS-B", jac=True, options={"maxiter": 3000})
            if best is None or found.fun < best.fun:
                best = found
        self.turn, self.read, self.base = self._unpack(best.x)
        if self.reader:
            self.reader.fit(z @ self.turn, y)
        return self

    def chances(self, z):
        along = self.fisher.rounded(z) @ self.turn
        return self.reader.chances(along) if self.reader else softmax(along @ self.read + self.base, 1)


class Page:
    """The one dial the Accents page shows: West (California and the interior) against East, as a score. Then a six-way reader on it."""

    def __init__(self, west, east, reader=Reader):
        self.west, self.east, self.reader = west, east, reader()

    def fit(self, z, y):
        sided = np.isin(y, self.west + self.east)
        self.dial = Reader().fit(z[sided], np.isin(y[sided], self.west).astype(int))
        self.reader.fit(self._score(z), y)
        return self

    def _score(self, z):
        return self.dial.model.decision_function(z)[:, None]

    def chances(self, z):
        return self.reader.chances(self._score(z))


class Contest:
    """Regions guessed by each route, every row by a model that saw nobody in its fold.

    With `shown`, the models are taught on `x` and the held-out rows are read from `shown` instead, where it has a row.
    """

    def __init__(self, x, label, classes, person, folds, directions=64, shown=None):
        self.x, self.label, self.classes, self.person, self.folds, self.directions = x, label, classes, person, folds, directions
        self.shown = x if shown is None else shown
        self.has = np.isfinite(self.shown).all(1)

    def run(self, routes):
        out = {name: np.full((len(self.x), len(self.classes)), np.nan) for name in routes}
        for train, test in self.folds:
            test = test & self.has
            front = Front(self.directions).fit(self.x[train])
            z_train, z_test = front(self.x[train]), front(self.shown[test])
            for name, make in routes.items():
                out[name][test] = make().fit(z_train, self.label[train]).chances(z_test)
        self.scored = np.isfinite(next(iter(out.values()))).all(1)
        self.judge = Judge(self.label[self.scored], self.person[self.scored], self.classes)
        self.guess = {name: c[self.scored].argmax(1) for name, c in out.items()}
        self.chances = {name: c[self.scored] for name, c in out.items()}
        return self

    def values(self, name):
        return self.judge.values(self.guess[name])

    def balanced(self):
        return {name: self.judge.balanced(g) for name, g in self.guess.items()}

    def gain(self, name, base):
        return self.judge.gain(self.guess[name], self.guess[base])

    def by_class(self, name):
        return dict(zip(self.classes, self.judge.by_class(self.guess[name])))

    def told_apart(self, name):
        truth = self.label[self.scored]
        return {c: self.judge.ranked(self.chances[name][:, k], truth == k) for k, c in enumerate(self.classes)}


def ladder(most=5, **how):
    return {f"dials_{r}": (lambda r=r: Through(r, **how)) for r in range(1, most + 1)}


class Attack:
    def __init__(self):
        self.r = r = Rows()
        self.regions = Regions(r.lat, r.lng)
        self.six = self.regions.six

    def _contest(self, folds, label=None, classes=SIX, x=None, directions=64):
        label = self.six if label is None else label
        x = self.r.heard if x is None else x
        return Contest(x, label, classes, self.r.person, folds, directions)

    def _one_and_five(self, folds, label=None, x=None, directions=64, **how):
        found = self._contest(folds, label, x=x, directions=directions).run(
            {"dials_1": lambda: Through(1, **how), "dials_2": lambda: Through(2, **how), "dials_5": lambda: Through(5, **how)}
        )
        return found.balanced() | {"five_over_one": found.gain("dials_5", "dials_1"), "two_over_one": found.gain("dials_2", "dials_1")}

    def authors_code(self):
        """`Contest` from dials.py on its own folds, fed the cached rows and my labels. Should be results.json to the digit."""
        sys.path.insert(0, str(STUDY))
        from dials import Contest as Theirs

        found = Theirs(self.r.person, self.six, SIX).report(self.r.heard)
        gaps = Theirs(self.r.person, self.six, SIX).report(self.r.gaps)
        keep = [f"dials_{r}" for r in range(1, 6)] + ["every_direction", "two_over_one", "all_over_one"]
        return {"calls": {k: found[k] for k in keep}, "quiet_gaps": {k: gaps[k] for k in keep}}

    def mine(self):
        """My folds, six ways of dealing recordists; my dials, reader and scoring."""
        runs = [
            self._contest(Deal(self.r.person, self.six, seed=seed)).run(ladder() | {"every_direction": Plain})
            for seed in range(SEEDS)
        ]
        first = runs[0]
        scores = {name: [run.balanced()[name][0] for run in runs] for name in first.guess}
        return {
            "first_dealing": first.balanced(),
            "five_over_one": first.gain("dials_5", "dials_1"),
            "two_over_one": first.gain("dials_2", "dials_1"),
            "three_over_two": first.gain("dials_3", "dials_2"),
            "five_over_three": first.gain("dials_5", "dials_3"),
            "every_direction_over_five": first.gain("every_direction", "dials_5"),
            "across_dealings_mean_low_high": {n: [np.mean(v), min(v), max(v)] for n, v in scores.items()},
            "share_right_by_region": {n: first.by_class(n) for n in ("dials_1", "dials_2", "dials_3", "dials_5")},
            "told_from_the_rest": {n: first.told_apart(n) for n in ("dials_1", "dials_2", "dials_5")},
        }

    def one_dial_other_ways(self):
        """If any single direction, read any way, came near five dials, place would have one dial after all."""
        west, east = [0, 1], [3, 4, 5]
        routes = {
            "fisher_first_dial_straight_reader": lambda: Through(1),
            "fisher_first_dial_any_reading": lambda: Through(1, reader=Boosted),
            "fisher_first_dial_regions_counted_by_rows": lambda: Through(1, weigh="rows"),
            "best_single_direction_for_the_six_way_guess": lambda: Rank(1),
            "best_single_direction_any_reading": lambda: Rank(1, reader=Boosted),
            "the_pages_dial_straight_reader": lambda: Page(west, east),
            "the_pages_dial_any_reading": lambda: Page(west, east, Boosted),
            "best_two_directions": lambda: Rank(2),
            "best_three_directions": lambda: Rank(3),
            "best_five_directions": lambda: Rank(5),
            "fisher_two_dials_any_reading": lambda: Through(2, reader=Boosted),
            "fisher_five_dials": lambda: Through(5),
        }
        runs = [self._contest(Deal(self.r.person, self.six, seed=seed)).run(routes) for seed in range(2)]
        first = runs[0]
        out = {name: first.balanced()[name] + [runs[1].balanced()[name][0]] for name in routes}
        out["five_dials_over_the_best_single_direction_any_reading"] = first.gain("fisher_five_dials", "best_single_direction_any_reading")
        out["five_dials_over_the_best_single_direction"] = first.gain("fisher_five_dials", "best_single_direction_for_the_six_way_guess")
        out["best_three_over_best_two"] = first.gain("best_three_directions", "best_two_directions")
        out["best_two_over_best_one"] = first.gain("best_two_directions", "best_single_direction_for_the_six_way_guess")
        out["share_right_by_region_best_single_direction"] = first.by_class("best_single_direction_for_the_six_way_guess")
        return out

    def how_built(self):
        folds = lambda: Deal(self.r.person, self.six, seed=0)  # noqa: E731
        out = {}
        for directions in (8, 16, 32, 64, 128, 256):
            out[f"{directions}_directions"] = self._one_and_five(folds(), directions=directions)
        for ridge in (0.0, 1e-3, 0.1, 1.0):
            out[f"ridge_{ridge}"] = self._one_and_five(folds(), ridge=ridge)
        out["regions_counted_by_rows"] = self._one_and_five(folds(), weigh="rows")
        return out

    def _stricter(self):
        """Recordists joined when they recorded within 1 km on one day, or within 200 m on any day."""
        r = self.r
        people, who = np.unique(r.person, return_inverse=True)
        parent = np.arange(len(people))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        for i in range(len(r.lat) - 1):
            away = kilometres(r.lat[i], r.lng[i], r.lat[i + 1 :], r.lng[i + 1 :])
            near = (away < 0.2) | ((away < 1.0) & (r.day[i + 1 :] == r.day[i]))
            for j in np.flatnonzero(near & (who[i + 1 :] != who[i])):
                parent[find(who[i])] = find(who[i + 1 + j])
        return np.array([find(i) for i in who]).astype(str)

    def how_dealt(self):
        r, out = self.r, {}
        joined = self._stricter()
        out["people_joined_on_a_shared_spot_or_outing"] = {"groups": len(set(joined)), "from_recordists": len(set(r.person))} | self._one_and_five(
            Deal(joined, self.six, seed=0)
        )
        for high, wide in ((2.0, 2.5), (5.0, 5.0)):
            folds = Ground.blocks(r.lat, r.lng, r.person, self.six, high, wide)
            out[f"map_blocks_{high:g}_by_{wide:g}_held_out_whole"] = {"blocks": folds.pieces} | self._one_and_five(folds)
        state = np.where(r.state == "", "none", r.state)
        folds = Ground(state, r.person, self.six, parts=10)
        out["states_held_out_whole_ten_folds"] = {"states": folds.pieces} | self._one_and_five(folds)
        return out

    def by_archive(self):
        r, out = self.r, {}
        for archive in ("A", "B"):
            label = np.where(r.archive == archive, self.six, -1)
            out[f"archive_{archive}_alone"] = {"recordings": int((label >= 0).sum())} | self._one_and_five(Deal(r.person, label, seed=0), label)
        for taught, scored in (("A", "B"), ("B", "A")):
            train = r.archive == taught
            test = (r.archive == scored) & ~np.isin(r.person, r.person[train])
            found = self._contest([(train, test)]).run({"dials_1": lambda: Through(1), "dials_5": lambda: Through(5)})
            out[f"taught_on_{taught}_scored_on_recordists_only_in_{scored}"] = {"recordings": int(test.sum())} | found.balanced() | {
                "five_over_one": found.gain("dials_5", "dials_1")
            }
        return out

    def labels_dealt(self, deals=5):
        found = [self._one_and_five(Deal(self.r.person, self.six, seed=0), Dealt(self.r.person, self.six, seed).label) for seed in range(deals)]
        return {name: [np.mean([f[name][0] for f in found]), min(f[name][0] for f in found), max(f[name][0] for f in found)] for name in found[0]}

    def even_regions(self):
        """Every region cut to the same number of recordists, so the dials and the reader cannot lean on the big ones."""
        r, found = self.r, []
        people, who = np.unique(r.person, return_inverse=True)
        tally = np.zeros((len(people), 6))
        np.add.at(tally, (who, self.six), 1)
        home = tally.argmax(1)
        even = int(np.bincount(home, minlength=6).min())
        for seed in range(3):
            rng = np.random.default_rng(seed)
            chosen = np.concatenate([rng.choice(np.flatnonzero(home == c), even, replace=False) for c in range(6)])
            label = np.where(np.isin(who, chosen) & (self.six == home[who]), self.six, -1)
            found.append(self._one_and_five(Deal(r.person, label, seed=seed), label))
        return {"recordists_per_region": even} | {name: [np.mean([f[name][0] for f in found])] + found[0][name][1:] for name in found[0]}

    def east_pooled(self):
        """California, the interior West, the Northwest coast, and the East as one: how many dials does the West need by itself?"""
        label = self.regions.four
        found = self._contest(Deal(self.r.person, label, seed=0), label, FOUR).run(ladder(3) | {"every_direction": Plain})
        return found.balanced() | {
            "two_over_one": found.gain("dials_2", "dials_1"),
            "three_over_two": found.gain("dials_3", "dials_2"),
            "share_right_by_region": {n: found.by_class(n) for n in ("dials_1", "dials_2", "dials_3")},
        }


if __name__ == "__main__":
    STEPS = ("authors_code", "mine", "one_dial_other_ways", "how_built", "how_dealt", "by_archive", "labels_dealt", "even_regions", "east_pooled")
    Reported("0623 audit: one dial or five", HERE / "dials.json").run(Attack(), sys.argv[1:] or STEPS)
