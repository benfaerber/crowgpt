"""Score the two planned tests once every listed checklist is in.

    crowgpt/.venv/bin/python experiments/0329-who-else-was-there/run.py
    ... run.py --rehearse    the same code on invented reports
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
from scipy.stats import rankdata, spearmanr
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler

from checklists import Report, ReportReader
from outings import CACHE, DATA, Outing, OutingSounds

HERE = Path(__file__).resolve().parent
COUNT_HEAD = DATA / "experiments" / "0109-crow-count" / "count_head.joblib"
PENALTIES = (0.0003, 0.001, 0.003, 0.01, 0.03)
FOLDS = 5
RESAMPLES = 5000
AUC_BAR = 0.58
MARGIN_BAR = 0.03


def digest(text: str) -> int:
    return int(hashlib.sha256(text.encode()).hexdigest(), 16)


def held_out(observer: str) -> bool:
    return digest(observer) % 2 == 1


@dataclass
class Sample:
    outings: list[Outing]
    reports: list[Report]

    def __post_init__(self):
        self.observers = np.array([outing.observer for outing in self.outings])
        self.raptor = np.array([report.raptor for report in self.reports], dtype=int)

    def where(self, keep) -> "Sample":
        pairs = [(o, r) for o, r in zip(self.outings, self.reports) if keep(o, r)]
        return Sample([o for o, _ in pairs], [r for _, r in pairs])

    def with_both_kinds(self) -> "Sample":
        kinds = defaultdict(set)
        for observer, raptor in zip(self.observers, self.raptor):
            kinds[observer].add(raptor)
        return self.where(lambda outing, _: len(kinds[outing.observer]) == 2)

    def sound(self, part: str) -> np.ndarray:
        return self.centred(np.stack([getattr(outing, part) for outing in self.outings]))

    def circumstances(self) -> np.ndarray:
        return self.centred(np.array([report.circumstances() for report in self.reports]))

    def centred(self, values: np.ndarray) -> np.ndarray:
        values = values.astype(np.float64).copy()
        for observer in np.unique(self.observers):
            own = self.observers == observer
            values[own] -= values[own].mean(axis=0)
        return values


class ByObserver:
    """A statistic worked out inside each observer, then averaged over them."""

    @staticmethod
    def auc(sample: Sample, score: np.ndarray) -> dict[str, float]:
        result = {}
        for observer in np.unique(sample.observers):
            own = sample.observers == observer
            label, ranks = sample.raptor[own], rankdata(score[own])
            positive, negative = label.sum(), (1 - label).sum()
            if positive and negative:
                result[observer] = (ranks[label == 1].sum() - positive * (positive + 1) / 2) / (positive * negative)
        return result

    @staticmethod
    def summary(values: np.ndarray) -> dict:
        draws = np.random.default_rng(0).integers(0, len(values), (RESAMPLES, len(values)))
        low, high = np.quantile(values[draws].mean(axis=1), [0.025, 0.975])
        return {"mean": float(values.mean()), "low": float(low), "high": float(high), "observers": len(values)}


class RaptorModel:
    """Logistic regression on observer-centred sound, each observer counting
    the same, with the penalty chosen by folds over development observers."""

    def __init__(self, part: str | None, remove_circumstances: bool = False):
        self.part = part
        self.remove_circumstances = remove_circumstances

    def fit(self, sample: Sample) -> "RaptorModel":
        folds = np.array([digest("fold" + observer) % FOLDS for observer in sample.observers])
        scores = {}
        for penalty in PENALTIES:
            score = np.zeros(len(folds))
            for fold in np.unique(folds):
                train = sample.where(lambda o, _: digest("fold" + o.observer) % FOLDS != fold)
                test = sample.where(lambda o, _: digest("fold" + o.observer) % FOLDS == fold)
                self._fit(train, penalty)
                score[folds == fold] = self.score(test)
            scores[penalty] = float(np.mean(list(ByObserver.auc(sample, score).values())))
        self.penalty = max(scores, key=scores.get)
        self.development_auc = scores[self.penalty]
        return self._fit(sample, self.penalty)

    def _fit(self, sample: Sample, penalty: float) -> "RaptorModel":
        features = self._features(sample, learn=True)
        self.scaler = StandardScaler().fit(features)
        share = defaultdict(int)
        for observer in sample.observers:
            share[observer] += 1
        weight = np.array([1 / share[observer] for observer in sample.observers])
        self.model = LogisticRegression(C=penalty, class_weight="balanced", max_iter=3000)
        self.model.fit(self.scaler.transform(features), sample.raptor, sample_weight=weight)
        return self

    def _features(self, sample: Sample, learn: bool) -> np.ndarray:
        if self.part is None:
            return sample.circumstances()
        sound = sample.sound(self.part)
        if not self.remove_circumstances:
            return sound
        if learn:
            self.explained = Ridge(alpha=1.0, fit_intercept=False).fit(sample.circumstances(), sound)
        return sound - self.explained.predict(sample.circumstances())

    def score(self, sample: Sample) -> np.ndarray:
        return self.model.decision_function(self.scaler.transform(self._features(sample, learn=False)))


class CrowdControl:
    def __init__(self):
        self.head = joblib.load(COUNT_HEAD)

    def correlations(self, sample: Sample) -> np.ndarray:
        counted = sample.where(lambda _, report: report.crows is not None)
        crowd = np.array([self.head.predict_proba(outing.crow)[:, 1].mean() for outing in counted.outings])
        count = np.array([report.crows for report in counted.reports])
        values = []
        for observer in np.unique(counted.observers):
            own = counted.observers == observer
            if own.sum() >= 3 and len(set(count[own])) > 1 and len(set(crowd[own])) > 1:
                values.append(spearmanr(crowd[own], count[own]).statistic)
        return np.array(values)


class Experiment:
    def __init__(self, sample: Sample):
        self.development = sample.where(lambda o, _: not held_out(o.observer))
        self.held_out = sample.where(lambda o, _: held_out(o.observer))

    def run(self) -> dict:
        control = ByObserver.summary(CrowdControl().correlations(self.held_out))
        results = {"control": control | {"passed": control["low"] > 0}}
        if not results["control"]["passed"]:
            return results
        for name, keep in (("tight", lambda _, r: r.tight), ("all_complete", lambda _, r: r.complete)):
            results[name] = self.compare(
                self.development.where(keep).with_both_kinds(), self.held_out.where(keep).with_both_kinds(),
            )
        primary = results["tight"]
        results["passed"] = bool(
            primary["calls"]["mean"] >= AUC_BAR and primary["calls"]["low"] > 0.5
            and primary["calls_minus_background"]["mean"] >= MARGIN_BAR
        )
        return results

    @staticmethod
    def compare(train: Sample, test: Sample) -> dict:
        models = {
            "calls": RaptorModel("crow_mean"),
            "background": RaptorModel("background_mean"),
            "circumstances": RaptorModel(None),
            "calls_without_circumstances": RaptorModel("crow_mean", remove_circumstances=True),
            "background_without_circumstances": RaptorModel("background_mean", remove_circumstances=True),
        }
        result, by_observer = {"train_outings": len(train.outings), "test_outings": len(test.outings)}, {}
        for name, model in models.items():
            model.fit(train)
            by_observer[name] = np.array(list(ByObserver.auc(test, model.score(test)).values()))
            result[name] = ByObserver.summary(by_observer[name]) | {
                "penalty": model.penalty, "development_auc": model.development_auc,
            }
        result["calls_minus_background"] = ByObserver.summary(by_observer["calls"] - by_observer["background"])
        spread = by_observer["calls"].std(ddof=1) / np.sqrt(len(by_observer["calls"]))
        result["smallest_auc_seen_80_percent_of_the_time"] = float(0.5 + 2.8 * spread)
        return result


class InventedReports:
    """Reports with the rough mix of real ones, and a raptor effect of a
    chosen size planted in the calls."""

    def __init__(self, outings: list[Outing], strength: float, seed: int):
        self.random = np.random.default_rng(seed)
        self.outings = outings
        self.strength = strength
        head = joblib.load(COUNT_HEAD)
        self.crowd = np.array([head.predict_proba(outing.crow)[:, 1].mean() for outing in outings])

    def sample(self) -> Sample:
        raptor = self.random.random(len(self.outings)) < 0.35
        direction = self.random.normal(size=self.outings[0].crow.shape[1])
        spread = np.concatenate([outing.crow[:1] for outing in self.outings]).std(axis=0)
        outings, reports = [], []
        for outing, seen, crowd in zip(self.outings, raptor, self.crowd):
            moved = outing.crow + seen * self.strength * direction * spread
            outings.append(Outing(outing.checklist, outing.observer, moved.astype(np.float32), outing.background))
            reports.append(Report(
                crows=1 + int(self.random.poisson(1 + 8 * crowd)), raptor=bool(seen), complete=True,
                hours=float(self.random.choice([0.25, 0.9])), km=0.5, species=int(self.random.integers(5, 40)),
                month=int(self.random.integers(1, 13)), hour=float(self.random.uniform(6, 19)),
            ))
        return Sample(outings, reports)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rehearse", action="store_true")
    options = parser.parse_args()
    outings = OutingSounds().load()
    if options.rehearse:
        for strength in (0.0, 0.1, 0.3):
            results = Experiment(InventedReports(outings, strength, seed=1).sample()).run()
            print(strength, json.dumps(results, indent=1))
        return
    reader = ReportReader()
    reports = [reader.read(outing.checklist) for outing in outings]
    failed = json.loads((CACHE / "failures.json").read_text())
    missing = [o.checklist for o, r in zip(outings, reports) if r is None and o.checklist not in failed]
    if missing:
        raise SystemExit(f"{len(missing)} checklists still to fetch; scoring waits for the whole list.")
    pairs = [(o, r) for o, r in zip(outings, reports) if r is not None]
    results = Experiment(Sample([o for o, _ in pairs], [r for _, r in pairs])).run()
    (HERE / "results.json").write_text(json.dumps(results, indent=1))
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
