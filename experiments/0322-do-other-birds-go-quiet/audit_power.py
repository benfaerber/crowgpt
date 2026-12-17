"""Audit, second part: the same tests with BirdNET's songbird score, how large a real hush would look, and the alarm label on unseen people.

    crowgpt/.venv/bin/python experiments/0322-do-other-birds-go-quiet/audit_power.py

Adds to audit.json. Test half only.
"""

import json
import sqlite3
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np
from audit import CACHE, DATA, HERE, TIMELINES, Audit, View, contrast
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# Share of the counted notes that were birds, read blind from spectrograms of 22 kept bout sides.
BY_EYE = [1, 7 / 15, 4 / 6, 6 / 11, 1, 0, 4 / 5, 1 / 3, 1, 1 / 2, 1, 1 / 4, 3 / 5, 0, 1, 1, 0, 1, 1, 1, 1, 5 / 7]
SHARES = (0.1, 0.2, 0.3, 0.4, 0.5, 0.7, 1.0)


def named(view: View) -> float:
    sides = [np.mean([max(view.raw.windows[s, k]["songbirds"].values(), default=0.0) for k in (0, 1, 2)]) for s in ("before", "after")]
    return contrast(*sides)


class AlarmTest:
    """Weighted regression of the change on alarm-like, each person weighing the same, people resampled."""

    def __init__(self, audit: Audit):
        self.bouts, self.every = audit.rows("bout"), [v for v in audit.views if v.kind == "bout" and self.caws(v).any()]
        self.head = joblib.load(CACHE / "head_alarm-like.joblib")
        self.crowd = joblib.load(DATA / "0109-crow-count" / "count_head.joblib")
        self.corvus = None
        self.score = np.array([self.alarm(v) for v in self.bouts])
        self.yes = (self.score >= self.head["cut"]).astype(float)
        self.traits = np.array([self.covariates(v) for v in self.bouts])
        self.who = np.array([v.who for v in self.bouts])

    @staticmethod
    def caws(view: View) -> np.ndarray:
        c = view.raw.caws
        return (c[:, 5] >= 0.2) & (c[:, 2] >= view.raw.on - 0.3) & (c[:, 2] <= view.raw.off + 0.3)

    def vector(self, view: View) -> np.ndarray:
        return view.raw.vectors[self.caws(view)].astype(float).mean(0)

    def alarm(self, view: View) -> float:
        return float(self.head["model"].decision_function(self.vector(view)[None])[0])

    def covariates(self, view: View) -> list[float]:
        mine, (first, last) = self.caws(view), view.raw.facts["windows"]
        windows = np.load(TIMELINES.parent / "embeddings" / f"r{view.rid}.npy")[first:last + 1].astype(np.float32)
        return [np.median(view.raw.caws[mine, 4]), self.crowd.predict_proba(windows)[:, 1].mean(),
                np.log(view.raw.off - view.raw.on), np.log(mine.sum())]

    def free_rows(self, audit: Audit) -> tuple[list[View], np.ndarray, np.ndarray]:
        """Call-free moments carrying the mean traits of their recording's bouts."""
        mine = defaultdict(list)
        for i, v in enumerate(self.bouts):
            mine[v.rid].append(i)
        rows = [v for v in audit.rows("free") if v.rid in mine]
        return rows, np.array([self.yes[mine[v.rid]].mean() for v in rows]), np.array([self.traits[mine[v.rid]].mean(0) for v in rows])

    def fit(self, change: np.ndarray, rng, draws: int = 2000, term=None, traits=None, who=None) -> dict:
        ok = np.isfinite(change)
        term, who = self.yes if term is None else term, self.who if who is None else who
        z = (self.traits if traits is None else traits)[ok]
        X = np.column_stack([np.ones(ok.sum()), term[ok], (z - z.mean(0)) / z.std(0)])
        names, index = np.unique(who[ok], return_inverse=True)
        w = 1 / np.bincount(index)[index]
        gram, cross = np.zeros((len(names), 6, 6)), np.zeros((len(names), 6))
        np.add.at(gram, index, w[:, None, None] * X[:, :, None] * X[:, None, :])
        np.add.at(cross, index, (w * change[ok])[:, None] * X)
        pick = rng.integers(0, len(names), (draws, len(names)))
        boot = np.array([np.linalg.lstsq(gram[p].sum(0), cross[p].sum(0), rcond=None)[0][1] for p in pick])
        value = np.linalg.solve(gram.sum(0), cross.sum(0))[1]
        return {"value": round(float(value), 4), "interval": np.percentile(boot, [2.5, 97.5]).round(4).tolist(),
                "p": round(float(min(1, 2 * min((boot <= 0).mean(), (boot >= 0).mean()))), 4),
                "se": round(float(boot.std()), 4), "people": len(names), "moments": int(ok.sum())}


class Planted:
    """Songbirds silenced after a share of bouts while every other sound carries on."""

    def __init__(self, audit: Audit, alarm: AlarmTest, how: str):
        self.how, self.alarm = how, alarm
        self.bouts, self.free = audit.rows("bout"), audit.rows("free")
        self.pool, everyone = defaultdict(list), []
        for v in audit.views:
            if v.songless:
                self.pool[v.who].append(v.notes("after"))
                everyone.append(v.notes("after"))
        self.everyone = everyone
        self.sides = np.array([[v.notes("before"), v.notes("after")] for v in self.bouts])
        self.free_sides = np.array([[v.notes("before"), v.notes("after")] for v in self.free])
        self.who = np.array([v.who for v in self.bouts])
        self.free_who = np.array([v.who for v in self.free])

    def left_over(self, after: float, who: str, rng) -> float:
        if self.how == "everything removed":
            return 0.0
        if self.how == "by eye":
            return after * (1 - rng.choice(BY_EYE))
        return min(after, rng.choice(self.pool.get(who) or self.everyone))

    @staticmethod
    def change(sides: np.ndarray) -> np.ndarray:
        total = sides.sum(1)
        return np.where(total > 0, (sides[:, 1] - sides[:, 0]) / np.where(total > 0, total, 1), np.nan)

    def trial(self, rng, share: float, only: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
        flip = lambda s: np.where(rng.random(len(s))[:, None] < 0.5, s, s[:, ::-1])  # noqa: E731
        bouts, free = flip(self.sides).copy(), flip(self.free_sides)
        hit = (rng.random(len(bouts)) < share) & (only if only is not None else True)
        for i in np.flatnonzero(hit):
            bouts[i, 1] = self.left_over(bouts[i, 1], self.who[i], rng)
        return self.change(bouts), self.change(free)

    @staticmethod
    def person_means(values: np.ndarray, who: np.ndarray, names: np.ndarray) -> np.ndarray:
        ok = np.isfinite(values)
        at = np.searchsorted(names, who[ok])
        n = np.bincount(at, minlength=len(names)).astype(float)
        return np.where(n > 0, np.bincount(at, values[ok], len(names)) / np.maximum(n, 1), np.nan)

    def first_question(self, share: float, rounds: int = 200) -> dict:
        names, hits, values = np.unique(np.r_[self.who, self.free_who]), 0, []
        for k in range(rounds):
            rng = np.random.default_rng([k, 1])
            bouts, free = self.trial(rng, share)
            x, y = self.person_means(bouts, self.who, names), self.person_means(free, self.free_who, names)
            pick = rng.integers(0, len(names), (1000, len(names)))
            boot = np.nanmean(x[pick], 1) - np.nanmean(y[pick], 1)
            values.append(np.nanmean(x) - np.nanmean(y))
            hits += np.percentile(boot, 97.5) < 0
        return {"change": round(float(np.mean(values)), 3), "found": round(hits / rounds, 2)}

    def alarm_question(self, share: float, rounds: int = 100) -> dict:
        hits, values = 0, []
        for k in range(rounds):
            rng = np.random.default_rng([k, 2])
            out = self.alarm.fit(self.trial(rng, share, self.alarm.yes == 1)[0], rng, 400)
            values.append(out["value"])
            hits += out["interval"][1] < 0
        return {"difference": round(float(np.mean(values)), 3), "found": round(hits / rounds, 2)}


class LabelCheck:
    """The alarm head refitted without a person, then heard on that person's own hand-labelled bouts."""

    def __init__(self, alarm: AlarmTest):
        self.alarm = alarm
        db = sqlite3.connect(f"file:{DATA.parent / 'corvid.db'}?mode=ro", uri=True)
        self.rid = {ref: rid for rid, ref in db.execute("SELECT id, source_ref FROM recordings WHERE slug = 'american-crow'")}
        self.caws = [c | {"rid": self.rid.get(Path(c["path"]).stem)} for c in joblib.load(CACHE / "labelled_caws.joblib") if c["corvus"] >= 0.2]

    def segments(self, without: str) -> tuple[np.ndarray, np.ndarray]:
        groups = defaultdict(list)
        for c in self.caws:
            if c["person"] != without:
                groups[c["segment"]].append(c)
        return (np.array([np.mean([c["vector"] for c in g], 0, dtype=float) for g in groups.values()]),
                np.array([g[0]["mob"] or g[0]["scold"] for g in groups.values()]).astype(int))

    def report(self) -> dict:
        labels = {c["segment"]: c for c in self.caws}.values()
        rows = []
        for v in self.alarm.every:
            mine = [c for c in labels if c["rid"] == v.rid and c["start"] < v.raw.off and c["end"] > v.raw.on]
            if mine:
                X, y = self.segments(v.who)
                model = make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=4000, class_weight="balanced")).fit(X, y)
                rows.append((v.who, any(c["mob"] or c["scold"] for c in mine), model.decision_function(self.alarm.vector(v)[None])[0], self.alarm.alarm(v)))
        truth, unseen, used = (np.array([r[k] for r in rows], float) for k in (1, 2, 3))
        cut = self.alarm.head["cut"]
        labelled = {c["rid"] for c in labels}
        return {"bouts_in_recordings_that_trained_the_head": sum(v.rid in labelled for v in self.alarm.bouts), "labelled_bouts_kept_or_not": len(rows),
                "people": len({r[0] for r in rows}), "labelled_alarm_like": int(truth.sum()),
                "auc_person_left_out": round(float(roc_auc_score(truth, unseen)), 3),
                "hit_rate": round(float((unseen[truth == 1] >= cut).mean()), 3), "false_rate": round(float((unseen[truth == 0] >= cut).mean()), 3),
                "agrees_as_used": round(float(((used >= cut) == truth).mean()), 3)}


def songbird_score_by_alarm(half: str) -> dict:
    """The alarm question asked of BirdNET's songbird score, which the README leaves out."""
    audit = Audit(half)
    test, rng = AlarmTest(audit), np.random.default_rng(6)
    score, sd = np.array([named(v) for v in test.bouts]), (test.score - test.score.mean()) / test.score.std()
    rows, yes, traits = test.free_rows(audit)
    low, high = np.percentile(test.score, [33.3, 66.7])
    ends = np.where((test.score <= low) | (test.score >= high), score, np.nan)
    groups = {name: audit.people.gap(audit.people.means([v for v, y in zip(test.bouts, test.yes) if y == flag], named))
              for name, flag in (("after alarm-like", 1), ("after other", 0))}
    return {"difference": test.fit(score, rng, 10_000), "per_sd": test.fit(score, rng, 10_000, sd),
            "top_less_bottom_third": test.fit(ends, rng, 10_000, (test.score >= high).astype(float)),
            "call_free_same_recordings": test.fit(np.array([named(v) for v in rows]), rng, 10_000, yes, traits, np.array([v.who for v in rows])),
            "alarm_like_bouts": int(test.yes.sum()), **groups}


def main():
    audit = Audit("test")
    alarm, rng = AlarmTest(audit), np.random.default_rng(5)
    notes = np.array([v.change for v in alarm.bouts])
    score = np.array([named(v) for v in alarm.bouts])
    out = {"songbird_score": audit.difference(named), "alarm_like_bouts": [int(alarm.yes.sum()), int((1 - alarm.yes).sum())],
           "alarm_notes": alarm.fit(notes, rng), "alarm_songbird_score": alarm.fit(score, rng), "label_check": LabelCheck(alarm).report(),
           "songbird_score_by_alarm": {h: songbird_score_by_alarm(h) for h in ("test", "development")}}
    for how in ("everything removed", "by eye", "songless moment of the same person"):
        planted = Planted(audit, alarm, how)
        out[f"hush: {how}"] = {"question_1": {s: planted.first_question(s) for s in (0.0, *SHARES)},
                               "question_2": {s: planted.alarm_question(s) for s in (0.0, 0.3, 0.5, 0.7, 1.0)}}
    saved = json.loads((HERE / "audit.json").read_text())
    (HERE / "audit.json").write_text(json.dumps(saved | {"part_two": out}, indent=1))
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
