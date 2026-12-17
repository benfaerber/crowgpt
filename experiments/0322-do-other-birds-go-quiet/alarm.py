"""A score for how alarm-like a caw is, from the caw alone in silence.

    ... alarm.py cut      cut the hand-labelled segments into single caws
    ... alarm.py fit      check the head across recordists and save it

Also counts which songbird names clean caws set off, so those can be ignored.
"""

import json
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed

import joblib
import numpy as np
from corpus import HERE, OUT, Corpus, Run
from caws import EventFinder, Gate, Sound
from labels import labelled_segments
from moments import CAW, Ear
from scan import SR, WORKERS, Scanner
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

TARGETS = {"alarm-like": ("mob", "scold"), "alarm call": ("mob", "scold", "alert")}
CLEAN_DB, CLEAN_CAW, CONFUSED_SHARE = 20.0, 0.5, 0.005


class SegmentCutter:
    ear: Ear

    @classmethod
    def start_worker(cls):
        cls.ear = Ear(Corpus())
        cls.finder = EventFinder(Gate())

    @classmethod
    def cut(cls, path: str, segments: list[dict]) -> list[dict]:
        audio, rows = Scanner.decode(path), []
        for segment in segments:
            t0, t1 = max(0.0, segment["start"] - 1.5), min(len(audio) / SR, segment["end"] + 1.5)
            if t1 - t0 < 1.0:
                continue
            sound = Sound(audio, t0, t1)
            for start, end, peak, _, over in cls.finder(sound, (t0, t1), [(segment["start"], segment["end"])]):
                scores, vector = cls.ear.alone(sound, start, end)
                songbirds = np.flatnonzero(cls.ear.species.songbird & (scores >= 0.1))
                rows.append({**segment, "corvus": float(scores[cls.ear.species.corvus].max()), "over": float(over),
                             "vector": vector.astype(np.float16), "songbirds": songbirds.tolist()})
        return rows


def cut():
    by_path = defaultdict(list)
    for segment in labelled_segments():
        by_path[segment["path"]].append(segment)
    run, caws = Run("0322 labelled caws", ["cut"]), []
    with run.stage("cut") as stage, ProcessPoolExecutor(WORKERS, initializer=SegmentCutter.start_worker) as pool:
        jobs = [pool.submit(SegmentCutter.cut, path, segments) for path, segments in by_path.items()]
        for done, job in enumerate(as_completed(jobs), 1):
            caws += job.result()
            if done % 20 == 0 or done == len(jobs):
                stage.update(done, len(jobs))
    joblib.dump(caws, OUT / "labelled_caws.joblib", compress=3)
    print(len(caws), "sounds from", len(by_path), "recordings")


class AlarmHead:
    """Mobbing or scolding against every other labelled call, averaged over the caws of a segment."""

    def __init__(self, target: str):
        self.target = target
        self.model = make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=4000, class_weight="balanced"))
        self.cut = float("nan")

    def segments(self, caws: list[dict]) -> tuple[np.ndarray, ...]:
        grouped = defaultdict(list)
        for caw in caws:
            if caw["corvus"] >= CAW:
                grouped[caw["segment"]].append(caw)
        rows = list(grouped.values())
        return (np.array([np.mean([c["vector"] for c in r], axis=0, dtype=np.float64) for r in rows]),
                np.array([any(r[0][f] for f in TARGETS[self.target]) for r in rows]).astype(int),
                np.array([r[0]["person"] for r in rows]), np.array([r[0]["crows"] for r in rows]),
                np.array([np.mean([c["over"] for c in r]) for r in rows]), np.array([r[0]["alert"] for r in rows]))

    def fit(self, caws: list[dict]) -> dict:
        X, y, people, crows, over, alert = self.segments(caws)
        score = np.zeros(len(y))
        for train, test in StratifiedGroupKFold(5, shuffle=True, random_state=322).split(X, y, people):
            score[test] = self.model.fit(X[train], y[train]).decision_function(X[test])
        self.model.fit(X, y)
        false, true, cuts = roc_curve(y, score)
        self.cut = float(cuts[np.argmax(true - false)])
        one, adult = crows == 1, (crows == 1) & (alert | (y == 1))
        return {"segments": len(y), "people": len(set(people)), "alarm_like": int(y.sum()),
                "auc_one_crow": self.interval(y[one], score[one], people[one]),
                "auc_one_crow_against_alert": (self.interval(y[adult], score[adult], people[adult])
                                               if 0 < y[adult].sum() < adult.sum() else None),
                "other_labels": int((y == 0).sum()), "other_labels_alert": int((alert & (y == 0)).sum()),
                "auc_all": self.interval(y, score, people), "auc_loudness_only_one_crow":
                self.interval(y[one], over[one], people[one]), "cut": self.cut,
                "hit_rate_one_crow": float((score[one & (y == 1)] >= self.cut).mean()),
                "false_rate_one_crow": float((score[one & (y == 0)] >= self.cut).mean())}

    @staticmethod
    def interval(y: np.ndarray, score: np.ndarray, people: np.ndarray) -> list[float]:
        rng, members = np.random.default_rng(0), [np.flatnonzero(people == p) for p in np.unique(people)]
        draws = []
        for _ in range(1000):
            pick = np.concatenate([members[i] for i in rng.integers(0, len(members), len(members))])
            if 0 < y[pick].sum() < len(pick):
                draws.append(roc_auc_score(y[pick], score[pick]))
        return [round(float(v), 3) for v in (roc_auc_score(y, score), *np.percentile(draws, [2.5, 97.5]))]

    def __call__(self, vectors: np.ndarray) -> float:
        return float(self.model.decision_function(np.mean(vectors, axis=0, dtype=np.float64)[None])[0])


def confused_names(caws: list[dict], species) -> dict[str, float]:
    clean = [c for c in caws if c["corvus"] >= CLEAN_CAW and c["over"] >= CLEAN_DB]
    counts = defaultdict(int)
    for caw in clean:
        for s in caw["songbirds"]:
            counts[species.common[s]] += 1
    return {"clean_caws": len(clean), "share": {n: round(k / len(clean), 4) for n, k in
                                                sorted(counts.items(), key=lambda x: -x[1]) if k / len(clean) >= CONFUSED_SHARE}}


def fit():
    caws = joblib.load(OUT / "labelled_caws.joblib")
    report = {"confused": confused_names(caws, Corpus().species)}
    for target in TARGETS:
        head = AlarmHead(target)
        report[target] = head.fit(caws)
        joblib.dump({"model": head.model, "cut": head.cut}, OUT / f"head_{target.replace(' ', '_')}.joblib")
    (HERE / "alarm_head.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    {"cut": cut, "fit": fit}[sys.argv[1]]()
