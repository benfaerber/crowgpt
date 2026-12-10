"""Score the readings against the blind labels of earlier experiments.

    evaluate.py --half development    every candidate, as often as needed
    evaluate.py --half held-out       the frozen readings only, once
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from typing import Callable

import numpy as np
from sklearn.metrics import roc_auc_score

from corpus import OUT_DIR, Corpus
from labels import PriorLabels, Sighting
from prompts import PromptBank
from readings import ClipReading
from tracks import ClipIndex

MIN_CLASS = 10
BOOTSTRAPS = 1000


@dataclass(frozen=True)
class Test:
    """One reading against one label: which sittings, which is the positive
    class, and the number the index gives."""

    name: str
    source: str
    truth: Callable[[Sighting], bool | None]
    score: Callable[[ClipReading, Sighting], float]
    bar: float
    frozen: bool = True


def field_is(field, positive, negative):
    def truth(sighting):
        value = sighting.fields.get(field)
        if value in positive:
            return True
        return False if value in negative else None
    return truth


def fixed_camera_raptor(sighting):
    if not sighting.fields.get("fixed_cam"):
        return None
    return field_is("predator_state", ("perched", "mixed", "on_ground"), ("absent",))(sighting)


def any_crow(sighting):
    return None if sighting.crow_count is None else sighting.crow_count != "0"


TESTS = (
    *(Test(f"R1 any crow in view ({source})", source, any_crow,
           lambda r, s: r.any_bird(*s.window), 0.85) for source in ("0126", "0127", "0128")),
    Test("R2 close vs far", "0127", field_is("scene_distance", ("close",), ("far",)),
         lambda r, s: r.bird_size(*s.window), 0.80),
    Test("R3 flying vs perched: crop embedding", "0128", field_is("caller_locomotion", ("flying",), ("perched",)),
         lambda r, s: r.looks_flying(*s.window), 0.80),
    Test("R3 flying vs perched: track speed", "0128", field_is("caller_locomotion", ("flying",), ("perched",)),
         lambda r, s: r.speed(*s.window), 0.80, frozen=False),
    Test("R4 camera pan", "0126", field_is("camera_pan_artifact", (True,), (False,)),
         lambda r, s: r.pan(*s.window), 0.75),
    Test("R5 raptor in view", "0123", fixed_camera_raptor, lambda r, s: r.raptor(*s.window), 0.80),
    Test("R6 food in view", "0127", field_is("food_visible", ("active_feeding", "human_offering"), ("none",)),
         lambda r, s: r.food(*s.window), 0.75),
    Test("R7 sky behind the bird: crop embedding", "0128", field_is("sky_background", (True,), (False,)),
         lambda r, s: r.sky(*s.window), 0.80),
    Test("R7 sky behind the bird: frame embedding", "0128", field_is("sky_background", (True,), (False,)),
         lambda r, s: r.sky_scene(*s.window), 0.80, frozen=False),
    Test("R8 arrival after the call", "0126", field_is("post_event", ("arrival",), ("stationary",)),
         lambda r, s: r.arrival(s.t_call), 0.70),
)


class Scorer:
    def __init__(self, held_out: bool):
        self.held_out = held_out
        self.labels = PriorLabels(Corpus.load())
        self.bank = PromptBank()
        self.readings = {}

    def reading(self, sighting: Sighting) -> ClipReading | None:
        key = sighting.clip.key
        if key not in self.readings:
            index = ClipIndex.of(key)
            self.readings[key] = ClipReading(index, self.bank) if index and index.readable else None
        return self.readings[key]

    def auc(self, test: Test) -> dict:
        rows = [(truth, test.score(reading, s), s.clip.uploader)
                for s in self.labels.of(test.source, self.held_out)
                if (truth := test.truth(s)) is not None and (reading := self.reading(s)) is not None]
        truth = np.array([row[0] for row in rows], dtype=bool)
        score = np.array([row[1] for row in rows])
        smaller = int(min(truth.sum(), (~truth).sum()))
        result = {"test": test.name, "positive": int(truth.sum()), "negative": int((~truth).sum()), "bar": test.bar}
        if smaller == 0:
            return {**result, "auc": None, "verdict": "not evaluable"}
        auc = float(roc_auc_score(truth, score))
        low, high = self._interval(truth, score, np.array([row[2] for row in rows]))
        verdict = "underpowered" if smaller < MIN_CLASS else ("pass" if auc >= test.bar else "fail")
        return {**result, "auc": round(auc, 3), "low": round(low, 3), "high": round(high, 3), "verdict": verdict}

    def count(self) -> dict:
        """R1's first half: the three-bin call against every sitting that has one."""
        pairs = [(s.crow_count, self.reading(s).crows_in_view(*s.window), self.reading(s).birds(*s.window))
                 for source in ("0126", "0127", "0128") for s in self.labels.of(source, self.held_out)
                 if s.crow_count is not None and self.reading(s) is not None]
        truth = np.array([p[0] for p in pairs])
        called = np.array([p[1] for p in pairs])
        table = {f"{t} called {c}": int(((truth == t) & (called == c)).sum())
                 for t in ("0", "1", "2+") for c in ("0", "1", "2+")}
        accuracy = float((truth == called).mean())
        return {"test": "R1 crows in view, three bins", "n": len(pairs), "accuracy": round(accuracy, 3),
                "bar": 0.70, "verdict": "pass" if accuracy >= 0.70 else "fail", "table": table}

    def raptor_kind(self) -> dict:
        pairs = [(s.predator, self.reading(s).raptor_kind(*s.window))
                 for s in self.labels.of("0123", self.held_out)
                 if s.predator in ("owl", "hawk", "eagle", "falcon") and self.reading(s) is not None
                 and s.fields.get("predator_state") in ("perched", "mixed", "on_ground")]
        right = sum(truth == called for truth, called in pairs)
        return {"test": "R5 which raptor (exploratory)", "n": len(pairs),
                "accuracy": round(right / max(len(pairs), 1), 3),
                "table": {f"{t} called {c}": sum(1 for a, b in pairs if (a, b) == (t, c))
                          for t in ("owl", "hawk", "eagle", "falcon") for c in ("owl", "hawk", "eagle", "falcon", "none")
                          if any((a, b) == (t, c) for a, b in pairs)}}

    @staticmethod
    def _interval(truth, score, uploaders) -> tuple[float, float]:
        random = np.random.default_rng(129)
        names = np.unique(uploaders)
        members = {name: np.flatnonzero(uploaders == name) for name in names}
        draws = []
        for _ in range(BOOTSTRAPS):
            picked = np.concatenate([members[name] for name in random.choice(names, len(names))])
            if truth[picked].all() or not truth[picked].any():
                continue
            draws.append(roc_auc_score(truth[picked], score[picked]))
        return float(np.quantile(draws, 0.025)), float(np.quantile(draws, 0.975))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--half", required=True, choices=["development", "held-out"])
    args = parser.parse_args()
    held_out = args.half == "held-out"
    scorer = Scorer(held_out)
    results = [scorer.count(), *(scorer.auc(test) for test in TESTS if test.frozen or not held_out),
               scorer.raptor_kind()]
    for row in results:
        print(json.dumps(row))
    (OUT_DIR / f"results-{args.half}.json").write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
