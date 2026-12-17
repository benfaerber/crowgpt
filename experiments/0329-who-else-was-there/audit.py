"""Second look at 0329, written after its result was known.

    crowgpt/.venv/bin/python experiments/0329-who-else-was-there/audit.py [section ...]

Sections: numbers labels codes splits penalties permute circumstances added windows
"""

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import json
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from audit_corpus import DATA, GRID, HERE, MISSED_RAPTORS, Corpus, Ranker, Within, interval, number
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(HERE.parents[1] / "crowgpt" / "src"))
sys.path.insert(0, str(HERE.parents[1] / "pipelines" / "ingest"))
from crowgpt.progress import Run  # noqa: E402

REPORT = HERE / "audit.json"
WORKERS = 3
VAGUE = frozenset("accipi buteo hawk falcon eagle1 owl1 diurap1 y00612".split())
WIDE = (1e-6, 1e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2, 0.1, 0.3, 1.0)


class Report:
    @staticmethod
    def save(section: str, value: dict) -> None:
        saved = json.loads(REPORT.read_text()) if REPORT.exists() else {}
        saved[section] = value
        REPORT.write_text(json.dumps(saved, indent=1) + "\n")
        print(section, json.dumps(value, indent=1), flush=True)


class Test:
    """One label set on one set of outings, scored the published way or over
    every observer in turn."""

    def __init__(self, corpus: Corpus, subset: str, label: np.ndarray, without: np.ndarray | None = None):
        self.corpus, self.label = corpus, label
        rows = np.setdiff1d(np.flatnonzero(getattr(corpus, subset)), [] if without is None else without)
        self.rows = rows[Within.both_kinds(label[rows], corpus.observer[rows])]

    def published(self, sound: np.ndarray, side: np.ndarray | None = None, grid: tuple = GRID):
        side = self.corpus.test_side if side is None else side
        train, test = self.rows[~side[self.rows]], self.rows[side[self.rows]]
        people, label = self.corpus.observer, self.label
        ranker = Ranker(grid).train(sound[train], label[train], people[train], self.corpus.fold[train])
        return Within.auc(ranker(sound[test], people[test]), label[test], people[test]), ranker

    def everyone(self, sound: np.ndarray, seed: int) -> np.ndarray:
        people = self.corpus.observer[self.rows]
        outer = np.array([number(f"outer{seed}{person}") % 5 for person in people])
        score = np.zeros(len(self.rows))
        for f in range(5):
            train, test = self.rows[outer != f], self.rows[outer == f]
            ranker = Ranker().train(sound[train], self.label[train], people[outer != f], self.corpus.fold[train])
            score[outer == f] = ranker(sound[test], people[outer == f])
        return Within.auc(score, self.label[self.rows], people)


    def stacked(self, sources: list[np.ndarray], seed: int) -> np.ndarray:
        """Each source scored by its own ranker, then weighed together, on unseen observers."""
        people, label = self.corpus.observer[self.rows], self.label[self.rows]
        outer = np.array([number(f"outer{seed}{person}") % 5 for person in people])
        score = np.zeros(len(self.rows))
        for f in range(5):
            train, test = outer != f, outer == f
            fold = self.corpus.fold[self.rows[train]]
            inner, final = np.zeros((train.sum(), len(sources))), np.zeros((test.sum(), len(sources)))
            for j, source in enumerate(sources):
                ranker = Ranker().train(source[self.rows[train]], label[train], people[train], fold)
                final[:, j] = ranker(source[self.rows[test]], people[test])
                for g in np.unique(fold):
                    learn = fold != g
                    part = Ranker().fit(source[self.rows[train]][learn], label[train][learn], people[train][learn], ranker.penalty)
                    inner[~learn, j] = part(source[self.rows[train]][~learn], people[train][~learn])
            weigher = Ranker().fit(inner, label[train], people[train], 1.0)
            score[test] = weigher(final, people[test])
        return Within.auc(score, label, people)


class Audit:
    SECTIONS = ("numbers", "labels", "codes", "splits", "penalties", "permute", "circumstances", "added", "windows")
    SUBSETS = ("short", "complete")

    def __init__(self):
        self.corpus = Corpus()
        self.sounds = {"calls": self.corpus.calls, "background": self.corpus.quiet}
        self.labels_by_name = {"published": self.corpus.raptor_published, "corrected": self.corpus.raptor}

    def test(self, subset: str, label: str = "corrected") -> Test:
        return Test(self.corpus, subset, self.labels_by_name[label])

    def numbers(self) -> dict:
        result = {}
        twice = np.unique([outing for pair in self.copied_pairs() for outing in pair])
        for label, without in (("published", None), ("corrected", None), ("corrected", twice)):
            for subset in self.SUBSETS:
                test, wins = Test(self.corpus, subset, self.labels_by_name[label], without), {}
                row = result[f"{subset}, {label} labels" + (", no repeated audio" if without is not None else "")] = {}
                for part, sound in self.sounds.items():
                    wins[part], ranker = test.published(sound)
                    row[part] = interval(wins[part]) | {"penalty": ranker.penalty}
                row["calls_less_background"] = interval(wins["calls"] - wins["background"])
        return result

    def labels(self) -> dict:
        c = self.corpus
        raw = c.checklists.raw
        day = defaultdict(list)
        for i, name in enumerate(c.names):
            day[raw[name]["locId"], raw[name]["obsDt"][:10]].append(i)
        crowded = [rows for rows in day.values() if len(rows) > 1]
        minute = defaultdict(list)
        for i, name in enumerate(c.names):
            minute[raw[name]["obsDt"], raw[name]["subnational1Code"]].append(i)
        twins = [(a, b) for rows in minute.values() for a in rows for b in rows
                 if a < b and c.observer[a] != c.observer[b] and self.overlap(raw[c.names[a]], raw[c.names[b]]) >= 0.8]
        return {
            "raptor_flips": {s: {"outings": int(getattr(c, s).sum()),
                                 "published": int(c.raptor_published[getattr(c, s)].sum()),
                                 "corrected": int(c.raptor[getattr(c, s)].sum())} for s in self.SUBSETS},
            "missed_codes": dict(Counter(o["speciesCode"] for r in raw.values() for o in r["obs"]
                                         if o["speciesCode"] in MISSED_RAPTORS).most_common()),
            "checklists_with_a_zero_count": sum(any(o["howManyStr"] == "0" for o in r["obs"]) for r in raw.values()),
            "crow_count_not_given": int(np.isnan(c.crows).sum()),
            "incomplete_checklists": int((~c.complete).sum()),
            "group_ids_seen_twice": sum(v > 1 for v in Counter(r["groupId"] for r in raw.values() if r.get("groupId")).values()),
            "same_place_and_day": len(crowded),
            "same_place_and_day_two_observers": sum(len(set(c.observer[r])) > 1 for r in crowded),
            "same_place_and_day_across_the_split": sum(len(set(c.test_side[r])) > 1 for r in crowded),
            "same_minute_state_and_species_two_observers": len(twins),
            "short_without_a_distance": sum(raw[n].get("effortDistanceKm") is None for n in c.names[c.short]),
            "nearly_identical_recordings": self.copies(),
        }

    @staticmethod
    def overlap(a: dict, b: dict) -> float:
        a, b = ({o["speciesCode"] for o in r["obs"]} for r in (a, b))
        return len(a & b) / len(a | b)

    def codes(self) -> dict:
        """Does the answer hang on which of the missed codes are believed?"""
        checklists, result = self.corpus.checklists, {}
        for name, extra in (("without_the_slash_code", MISSED_RAPTORS - {"y00612"}),
                            ("subspecies_only", MISSED_RAPTORS - VAGUE), ("vague_only", VAGUE)):
            wanted = checklists.raptor_codes | extra
            label = np.array([any(o["speciesCode"] in wanted for o in checklists.raw[n]["obs"]) for n in self.corpus.names])
            for subset in self.SUBSETS:
                test = Test(self.corpus, subset, label)
                result[f"{subset}, {name}"] = {part: interval(test.published(sound)[0]) for part, sound in self.sounds.items()}
        return result

    def copied_pairs(self) -> list[tuple[int, int]]:
        """Outings that hold the same audio, uploaded twice."""
        w = self.corpus.windows
        ids, row = np.unique(w.recording, return_inverse=True)
        mean = np.zeros((len(ids), w.embedding.shape[1]))
        np.add.at(mean, row, w.embedding)
        mean = mean / np.bincount(row)[:, None]
        mean = (mean - mean.mean(axis=0)) / mean.std(axis=0)
        mean /= np.linalg.norm(mean, axis=1, keepdims=True)
        outing = np.zeros(len(ids), dtype=int)
        outing[row] = self.corpus.row
        pairs = np.argwhere(np.triu(mean @ mean.T, 1) > 0.999)
        return [(outing[a], outing[b]) for a, b in pairs if outing[a] != outing[b]]

    def copies(self) -> dict:
        pairs, people = self.copied_pairs(), self.corpus.observer
        return {"pairs_on_two_outings": len(pairs), "by_two_observers": sum(bool(people[a] != people[b]) for a, b in pairs),
                "with_opposite_raptor_labels": sum(bool(self.corpus.raptor[a] != self.corpus.raptor[b]) for a, b in pairs)}

    def splits(self) -> dict:
        jobs = [(s, l, seed) for s in self.SUBSETS for l in self.labels_by_name for seed in range(100)]
        found = defaultdict(list)
        for (subset, label, _), row in zip(jobs, self.spread(split_job, jobs, "splits")):
            found[f"{subset}, {label} labels"].append(row)
        return {name: self.describe(np.array(rows)) for name, rows in found.items()}

    @staticmethod
    def describe(rows: np.ndarray) -> dict:
        names = ("half_split_calls", "half_split_background", "everyone_calls", "everyone_background",
                 "everyone_calls_low", "everyone_calls_high", "everyone_margin", "everyone_margin_low",
                 "everyone_margin_high", "observers")
        out = {n: {"median": round(float(np.median(v)), 3), "p5": round(float(np.percentile(v, 5)), 3),
                   "p95": round(float(np.percentile(v, 95)), 3)} for n, v in zip(names, rows.T)}
        out["half_split_meets_bar"] = round(float(np.mean(rows[:, 10])), 3)
        return out

    def penalties(self) -> dict:
        result = {}
        for label in self.labels_by_name:
            for subset in self.SUBSETS:
                test = self.test(subset, label)
                for part, sound in self.sounds.items():
                    _, ranker = test.published(sound, grid=WIDE)
                    held = {p: round(float(test.published(sound, grid=(p,))[0].mean()), 3) for p in WIDE}
                    result[f"{subset}, {label} labels, {part}"] = {
                        "development": {p: round(v, 3) for p, v in ranker.curve.items()}, "held_out": held,
                        "chosen_on_wide_grid": ranker.penalty,
                    }
        return result

    def permute(self) -> dict:
        jobs = [(s, l, seed) for s in self.SUBSETS for l in ("corrected",) for seed in range(-1, 100)]
        found = defaultdict(list)
        for (subset, label, _), row in zip(jobs, self.spread(permute_job, jobs, "permute")):
            found[f"{subset}, {label} labels"].append(row)
        result = {}
        for name, rows in found.items():
            real, null = np.array(rows[0]), np.array(rows[1:])
            result[name] = {
                part: {"real": round(real[i], 4), "null_mean": round(null[:, i].mean(), 4), "null_sd": round(null[:, i].std(), 4),
                       "p": round((1 + (null[:, i] >= real[i]).sum()) / (1 + len(null)), 4)}
                for i, part in enumerate(("held_out_calls", "held_out_margin", "everyone_calls", "everyone_margin"))
            }
        return result

    def circumstances(self) -> dict:
        c, result = self.corpus, {}
        effort = c.circumstances[:, [2, 3, 4]]
        for subset in self.SUBSETS:
            for label in self.labels_by_name:
                test = self.test(subset, label)
                row = result[f"{subset}, {label} labels"] = {}
                for name, values in (("species", effort[:, 2]), ("hours", effort[:, 0]), ("km", effort[:, 1]),
                                     ("crow_count", c.circumstances[:, 0]), ("call_windows", self.count(c.windows.is_call)),
                                     ("quiet_windows", self.count(c.windows.is_quiet))):
                    rows = test.rows[c.test_side[test.rows]]
                    row[f"{name}_alone"] = interval(Within.auc(values[rows], test.label[rows], c.observer[rows]))
                row["all_circumstances"] = interval(test.published(c.circumstances)[0])
                for part, sound in self.sounds.items():
                    for what, given in (("all_removed", c.circumstances), ("effort_removed", effort),
                                        ("all_but_crow_count_removed", c.circumstances[:, 2:])):
                        row[f"{part}_{what}"] = interval(self.without(test, sound, given))
                    row[f"{part}_matched_on_species"] = self.matched(test, sound)
        return result

    def added(self) -> dict:
        """What sound adds to a model that already knows the circumstances, over every observer."""
        jobs = [(s, l, seed) for s in self.SUBSETS for l in self.labels_by_name for seed in range(20)]
        found = defaultdict(list)
        for (subset, label, _), row in zip(jobs, self.spread(added_job, jobs, "added")):
            found[f"{subset}, {label} labels"].append(row)
        names = ("circumstances", "with_calls", "with_background", "gain_calls", "gain_calls_low", "gain_calls_high",
                 "gain_background", "gain_background_low", "gain_background_high")
        return {k: dict(zip(names, np.round(np.median(np.array(v), axis=0), 4).tolist())) for k, v in found.items()}

    def count(self, keep: np.ndarray) -> np.ndarray:
        return np.bincount(self.corpus.row[keep], minlength=len(self.corpus.names)).astype(float)

    def without(self, test: Test, sound: np.ndarray, given: np.ndarray) -> np.ndarray:
        """Circumstances removed from the sound, learned on the training side only."""
        c = self.corpus
        train = test.rows[~c.test_side[test.rows]]
        link = Ridge(alpha=1.0, fit_intercept=False).fit(
            Within.centre(given[train], c.observer[train]), Within.centre(sound[train], c.observer[train]))
        left = np.zeros_like(sound)
        left[test.rows] = (Within.centre(sound[test.rows], c.observer[test.rows])
                           - link.predict(Within.centre(given[test.rows], c.observer[test.rows])))
        return test.published(left)[0]

    def matched(self, test: Test, sound: np.ndarray) -> dict:
        """Only pairs of outings by one person with nearly the same number of species."""
        c = self.corpus
        train = test.rows[~c.test_side[test.rows]]
        rows = test.rows[c.test_side[test.rows]]
        ranker = Ranker().train(sound[train], test.label[train], c.observer[train], c.fold[train])
        score, species, wins = ranker(sound[rows], c.observer[rows]), c.circumstances[rows, 4], []
        for person in np.unique(c.observer[rows]):
            own = c.observer[rows] == person
            yes, no = own & test.label[rows], own & ~test.label[rows]
            near = np.abs(species[yes][:, None] - species[no][None, :]) < 0.2
            if near.any():
                gap = score[yes][:, None] - score[no][None, :]
                wins.append(((gap > 0) + 0.5 * (gap == 0))[near].mean())
        return interval(np.array(wins))

    def windows(self) -> dict:
        result = {"alarm_head": AlarmHead().check()}
        run = Run("0329 audit window scores", ["fit"])
        with run.stage("fit") as stage:
            for done, subset in enumerate(self.SUBSETS):
                tick = lambda step: stage.update(done * len(GRID) + step, len(GRID) * len(self.SUBSETS))
                result[subset] = WindowScores(self.corpus, self.test(subset)).run(tick)
        return result

    @staticmethod
    def spread(job, jobs: list, stage_name: str) -> list:
        run = Run(f"0329 audit {stage_name}", [stage_name])
        with run.stage(stage_name) as stage, ProcessPoolExecutor(WORKERS, initializer=start_worker) as pool:
            rows = []
            for row in pool.map(job, jobs, chunksize=4):
                rows.append(row)
                if len(rows) % 10 == 0 or len(rows) == len(jobs):
                    stage.update(len(rows), len(jobs))
        return rows


class AlarmHead:
    """Mobbing or scolding against other calls, from the hand-labelled three
    second windows that 0109 measured. Never sees a checklist."""

    def __init__(self):
        from corpus import LabelCorpus

        segments = [s for s in LabelCorpus().labeled_segments() if s.flags.get("crowCount") in (1, 2, 4)]
        with np.load(DATA / "experiments" / "0109-crow-count" / "segments.npz") as saved:
            segments = [s for s, there in zip(segments, saved["present"]) if there]
            self.windows = saved["X"].astype(np.float64)
        self.alarm = np.array([bool(s.flags.get("mob") or s.flags.get("scold")) for s in segments])
        self.young = np.array([bool(s.flags.get("begging")) for s in segments])
        self.file = np.array([s.file_id for s in segments])
        self.model = self.fresh().fit(self.windows, self.alarm)

    @staticmethod
    def fresh():
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=4000, class_weight="balanced"))

    def check(self) -> dict:
        score = np.zeros(len(self.alarm))
        for train, test in GroupKFold(5).split(self.windows, self.alarm, self.file):
            score[test] = self.fresh().fit(self.windows[train], self.alarm[train]).decision_function(self.windows[test])
        return {"auc_unseen_recordings": round(float(roc_auc_score(self.alarm, score)), 3),
                "alarm_windows": int(self.alarm.sum()), "other_windows": int((~self.alarm).sum())}

    def __call__(self, windows: np.ndarray) -> np.ndarray:
        return self.model.decision_function(windows)


class WindowScores:
    """Outings scored window by window instead of by their average."""

    def __init__(self, corpus: Corpus, test: Test):
        self.corpus, self.test = corpus, test
        wanted = np.zeros(len(corpus.names), dtype=bool)
        wanted[test.rows] = True
        self.keep = np.flatnonzero(corpus.windows.is_call & wanted[corpus.row])
        self.row = corpus.row[self.keep]
        self.sound = corpus.windows.embedding[self.keep].astype(np.float64)
        self.people = corpus.observer[self.row]

    def run(self, tick) -> dict:
        own = self.sound - self.observer_middle()
        result = {"call_windows": len(self.keep), "trained_on_windows": self.trained(own, tick)}
        alarm = AlarmHead()(self.sound)
        rows = self.test.rows
        result["alarm_head_everyone"] = {
            name: interval(Within.auc(score[rows], self.test.label[rows], self.corpus.observer[rows]))
            for name, score in self.pooled(alarm).items()
        }
        windows = np.bincount(self.row, minlength=len(self.corpus.names)).astype(float)
        result["alarm_head_top_given_window_count"] = interval(self.partial(self.pooled(alarm)["highest"], windows))
        return result

    def partial(self, score: np.ndarray, given: np.ndarray) -> np.ndarray:
        rows, people = self.test.rows, self.corpus.observer[self.test.rows]
        x = Within.centre(np.log(given[rows]), people)[:, None]
        y = Within.centre(score[rows], people)
        return Within.auc(y - LinearRegression(fit_intercept=False).fit(x, y).predict(x), self.test.label[rows], people)

    def observer_middle(self) -> np.ndarray:
        rows = self.test.rows
        people, who = np.unique(self.corpus.observer[rows], return_inverse=True)
        total = np.zeros((len(people), self.sound.shape[1]))
        np.add.at(total, who, self.corpus.calls[rows])
        middle = total / np.bincount(who)[:, None]
        return middle[np.searchsorted(people, self.people)]

    def trained(self, own: np.ndarray, tick) -> dict:
        side, label = self.corpus.test_side[self.row], self.test.label[self.row]
        per_outing = np.bincount(self.row, minlength=len(self.corpus.names))
        outings = Counter(self.corpus.observer[self.test.rows])
        weight = np.array([1 / (per_outing[r] * outings[p]) for r, p in zip(self.row, self.people)])
        result, curve = {}, {}
        for step, penalty in enumerate(GRID, 1):
            score = np.zeros(len(self.row))
            fold = self.corpus.fold[self.row]
            for f in range(5):
                model = self.fit(own, label, weight, ~side & (fold != f), penalty)
                score[fold == f] = model(own[fold == f])
            for name, pooled in self.pooled(score).items():
                curve[name, penalty] = self.auc(pooled, False).mean()
            tick(step)
        for name in self.pooled(np.zeros(len(self.row))):
            penalty = max(GRID, key=lambda p: curve[name, p])
            pooled = self.pooled(self.fit(own, label, weight, ~side, penalty)(own))[name]
            result[name] = interval(self.auc(pooled, True)) | {
                "penalty": penalty, "development": round(float(curve[name, penalty]), 3)}
        return result

    def auc(self, pooled: np.ndarray, side: bool) -> np.ndarray:
        rows = self.test.rows[self.corpus.test_side[self.test.rows] == side]
        return Within.auc(pooled[rows], self.test.label[rows], self.corpus.observer[rows])

    @staticmethod
    def fit(own: np.ndarray, label: np.ndarray, weight: np.ndarray, keep: np.ndarray, penalty: float):
        middle, spread = own[keep].mean(axis=0), own[keep].std(axis=0)
        spread[spread == 0] = 1
        model = LogisticRegression(C=penalty, class_weight="balanced", max_iter=1000)
        model.fit((own[keep] - middle) / spread, label[keep], sample_weight=weight[keep])
        return lambda values: (values - middle) / spread @ model.coef_[0]

    def pooled(self, score: np.ndarray) -> dict[str, np.ndarray]:
        order = np.lexsort((-score, self.row))
        row, score = self.row[order], score[order]
        rank = np.arange(len(row)) - np.searchsorted(row, row)
        size = np.bincount(row, minlength=len(self.corpus.names))

        def average(keep):
            return (np.bincount(row[keep], score[keep], len(size))
                    / np.maximum(np.bincount(row[keep], minlength=len(size)), 1))

        return {"mean": average(rank >= 0), "highest": average(rank == 0), "top_three": average(rank < 3),
                "top_quarter": average(rank < np.ceil(size[row] / 4))}


def start_worker() -> None:
    global AUDIT
    AUDIT = Audit()


def split_job(job: tuple) -> list[float]:
    subset, label, seed = job
    test = AUDIT.test(subset, label)
    side = np.array([number(f"half{seed}{person}") % 2 == 1 for person in AUDIT.corpus.observer])
    half = {part: test.published(sound, side)[0] for part, sound in AUDIT.sounds.items()}
    whole = {part: test.everyone(sound, seed) for part, sound in AUDIT.sounds.items()}
    calls, margin = interval(whole["calls"]), interval(whole["calls"] - whole["background"])
    first = interval(half["calls"])
    met = first["mean"] >= 0.58 and first["low"] > 0.5 and first["mean"] - half["background"].mean() >= 0.03
    return [half["calls"].mean(), half["background"].mean(), whole["calls"].mean(), whole["background"].mean(),
            calls["low"], calls["high"], margin["mean"], margin["low"], margin["high"], len(whole["calls"]), met]


def permute_job(job: tuple) -> list[float]:
    subset, name, seed = job
    label = AUDIT.labels_by_name[name].copy()
    test = Test(AUDIT.corpus, subset, label)
    if seed >= 0:
        rng = np.random.default_rng(seed)
        for person in np.unique(AUDIT.corpus.observer[test.rows]):
            own = test.rows[AUDIT.corpus.observer[test.rows] == person]
            test.label[own] = test.label[rng.permutation(own)]
    half = [test.published(sound)[0].mean() for sound in AUDIT.sounds.values()]
    whole = [test.everyone(sound, 0).mean() for sound in AUDIT.sounds.values()]
    return [half[0], half[0] - half[1], whole[0], whole[0] - whole[1]]


def added_job(job: tuple) -> list[float]:
    subset, label, seed = job
    test, given = AUDIT.test(subset, label), AUDIT.corpus.circumstances
    base, *more = (test.stacked([given, *extra], seed) for extra in ([], [AUDIT.corpus.calls], [AUDIT.corpus.quiet]))
    gains = [interval(one - base, 2000) for one in more]
    return [base.mean(), *(one.mean() for one in more), *(g[k] for g in gains for k in ("mean", "low", "high"))]


if __name__ == "__main__":
    audit = Audit()
    for section in sys.argv[1:] or Audit.SECTIONS:
        Report.save(section, getattr(audit, section)())
