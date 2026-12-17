"""Does the begging score behave as the calendar says it must, and does it clear young birds out of the adult set?"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from almanac import STAGES
from contrasts import Contrast, Units, season_side
from table import MEASURES, by_day
from within import WithinPerson

DRAWS = 5000


def person_mean(rows: list[dict], key: str, seed: int = 0) -> dict:
    """Mean over people of each person's own mean, with a bootstrap over people."""
    people = defaultdict(list)
    for r in rows:
        if r[key] is not None and np.isfinite(r[key]):
            people[r["who"]].append(r[key])
    if len(people) < 5:
        return {"people": len(people)}
    means = np.array([np.mean(v) for v in people.values()])
    draws = np.random.default_rng(seed).choice(means, (DRAWS, len(means))).mean(axis=1)
    return {"mean": float(means.mean()), "ci95": np.percentile(draws, [2.5, 97.5]).tolist(),
            "people": len(means), "recordings": sum(map(len, people.values()))}


class PositiveControl:
    """Share of recordings a frozen score fires on, through the year, in crow windows and in crow-free ones."""

    def __init__(self, table, key: str = "begs", background: str | None = "quiet_begs", rows: list[dict] | None = None):
        self.key, self.background = key, background
        self.rows = rows or table.scene()

    def _difference(self, rows: list[dict], key: str, high: str) -> dict:
        kept = [{**r, "clock": r["stage"]} for r in rows if r["stage"] in (high, "winter") and r[key] is not None]
        days = by_day(kept, (key, "log_seconds"))
        return WithinPerson([d[key] for d in days], [d["stage"] == high for d in days],
                            [[d["log_seconds"]] for d in days], [d["who"] for d in days]).report()

    def report(self, half: str) -> dict:
        rows = [r for r in self.rows if r["half"] == half]
        out = {"by_stage": {s: person_mean([r for r in rows if r["stage"] == s], self.key) for s in STAGES}}
        for stage in ("dependent_young", "eggs_and_nestlings", "pre_laying"):
            out[f"{stage}_minus_winter"] = self._difference(rows, self.key, stage)
        if self.background:
            out["background_by_stage"] = {s: person_mean([r for r in rows if r["stage"] == s], self.background) for s in STAGES}
            out["background_dependent_young_minus_winter"] = self._difference(rows, self.background, "dependent_young")
            gain, control = out["dependent_young_minus_winter"], out["background_dependent_young_minus_winter"]
            out["found"] = bool(gain["effect"] >= 0.10 and gain["ci95"][0] > 0 and gain["effect"] >= 2 * control["effect"])
        return out


class Screen:
    """The begging score against the age an observer wrote down for the bird."""

    def __init__(self, table):
        self.cut, rows = table.cut, []
        for row in table.rows:
            score = table.scores[row["id"]]["recording_begging"]
            if row["age"] in ("adult", "young") and score is not None:
                rows.append({**row, "score": score, "young": row["age"] == "young", "fires": float(score >= table.cut)})
        self.rows = rows

    def _block(self, rows: list[dict]) -> dict:
        young, adult = [r for r in rows if r["young"]], [r for r in rows if not r["young"]]
        out = {"young": person_mean(young, "fires"), "adult": person_mean(adult, "fires")}
        if len(young) >= 10 and len(adult) >= 10:
            out["auc"] = float(roc_auc_score([r["young"] for r in rows], [r["score"] for r in rows]))
        return out

    def report(self) -> dict:
        return {"cut": self.cut, "all": self._block(self.rows),
                **{a: self._block([r for r in self.rows if r["archive"] == a]) for a in ("macaulay", "second")},
                **{s: self._block([r for r in self.rows if r["stage"] == s]) for s in STAGES}}


class SeasonInBackground:
    """Can a trained ear tell a person's breeding-season recording from their winter one, with and without crows in it?"""

    def __init__(self, table):
        self.rows = []
        for row in table.rows:
            w, side = table.scores[row["id"]], season_side(row)
            if side and w["crow_mean"] is not None and w["quiet_mean"] is not None and w["recording_begging"] < table.cut:
                self.rows.append({"half": row["half"], "who": row["who"], "breeding": side == "breeding",
                                  **{k: w[k] / np.linalg.norm(w[k]) for k in ("crow_mean", "quiet_mean")}})

    def _score(self, key: str, half: str) -> dict:
        train = [r for r in self.rows if r["half"] == "development"]
        test = [r for r in self.rows if r["half"] == half]
        model = LogisticRegression(C=10, class_weight="balanced", max_iter=3000)
        model.fit(np.stack([r[key] for r in train]), [r["breeding"] for r in train])
        scores = model.decision_function(np.stack([r[key] for r in test]))
        people = defaultdict(lambda: ([], []))
        for r, s in zip(test, scores):
            people[r["who"]][r["breeding"]].append(s)
        ranks = [{"who": w, "rank": float(np.mean(0.5 + 0.5 * np.sign(np.subtract.outer(b, a))))}
                 for w, (a, b) in people.items() if a and b]
        return person_mean(ranks, "rank")

    def report(self) -> dict:
        return {half: {name: self._score(key, half) for name, key in (("crow_windows", "crow_mean"),
                                                                     ("crow_free_windows", "quiet_mean"))}
                for half in ("held_out", "second")}


def call_meter_control(table, half: str) -> dict:
    """The call meter with no learned score: birds marked young against adults, and summer against winter."""
    rows = [r for r in table.adult(screened=False) if r["half"] == half]
    units = Units(table.adult(True), MEASURES)
    marked = {m: {age: person_mean([r for r in rows if r["age"] == age], m) for age in ("adult", "young")} for m in MEASURES}
    for m, pair in marked.items():
        if all("mean" in v for v in pair.values()):
            pair["young_minus_adult_units"] = (pair["young"]["mean"] - pair["adult"]["mean"]) / units.scale[m]

    def side(row):
        return row["stage"] if row["stage"] in ("winter", "dependent_young") else None

    return {"marked_age": marked,
            "summer_minus_winter": Contrast(rows, half, side, ("winter", "dependent_young"), units).table()}
