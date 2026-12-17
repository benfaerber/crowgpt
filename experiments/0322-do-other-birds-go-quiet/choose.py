"""Pick the activity measure from known answers on development people. Reads no real bout.

    ... choose.py        writes settings.json
"""

import json
from collections import Counter

import joblib
import numpy as np
from activity import MEASURES, Contrast, Names, Rules, by_person, one_sample
from corpus import HERE, OUT
from mixtures import LEVELS_DB

MAX_ARTEFACT = 0.05


class KnownAnswers:
    def __init__(self):
        self.rules = Rules(Names())
        self.free = [m for m in joblib.load(OUT / "moments_development.joblib")
                     if m.kind == "free" and self.rules.refusal(m) is None]
        self.mixtures = joblib.load(OUT / "mixtures.joblib")
        self.rng = np.random.default_rng(322)

    def shift(self, pairs: list[tuple], measure: str) -> dict:
        """Change in D between two versions of one moment, averaged over people."""
        values = {}
        for who, changed, original in pairs:
            gap = self.rules.change(changed, measure) - self.rules.change(original, measure)
            if np.isfinite(gap):
                values.setdefault(who, []).append(gap)
        people = np.array([np.mean(v) for v in values.values()])
        return one_sample(people, self.rng) if len(people) else {}

    def crow_added(self, measure: str, level: float | None = None, gain: bool | None = None) -> dict:
        rows = [r for r in self.mixtures if r["outcome"] == "ok" and self.rules.refusal(r["mixed"]) is None
                and (level is None or r["level"] == level) and (gain is None or r["gain"] == gain)]
        return self.shift([(r["who"], r["mixed"], r["clean"]) for r in rows], measure) | {"mixtures": len(rows)}

    def hushed(self, measure: str, kind: str) -> dict:
        original = {(m.rid, m.on): m for m in self.free}
        pairs = [(r["who"], r[kind], original[r[kind].rid, r[kind].on]) for r in self.mixtures if r.get(kind)]
        return self.shift(pairs, measure)

    def spread(self, measure: str) -> tuple[float, int]:
        people = by_person(self.free, [self.rules.change(m, measure) for m in self.free])
        return float(np.std(list(people.values()), ddof=1)), len(people)

    def honest(self, measure: str, rounds: int = 400) -> float:
        """Share of p below 0.05 when call-free moments play the bouts."""
        values = np.array([self.rules.change(m, measure) for m in self.free])
        hits = 0
        for k in range(rounds):
            fake = np.random.default_rng(k).random(len(values)) < 0.5
            pick = lambda flags: by_person([m for m, f in zip(self.free, flags) if f], values[flags])  # noqa: B023, E731
            hits += Contrast(pick(fake), pick(~fake), seed=k, draws=1000).report()["p"] < 0.05
        return hits / rounds

    def card(self, measure: str) -> dict:
        spread, people = self.spread(measure)
        hush, crow = self.hushed(measure, "hush"), self.crow_added(measure)
        return {"spread_between_people": spread, "people": people, "full_hush": hush, "half_hush": self.hushed(measure, "half"),
                "crow_added": crow, "sensitivity": abs(hush["estimate"]) / spread,
                "by_level": {f"{level:+.0f} dB, {'gain' if gain else 'plain'}": self.crow_added(measure, level, gain)
                             for level in LEVELS_DB for gain in (False, True)},
                "plain": self.crow_added(measure, gain=False), "automatic_gain": self.crow_added(measure, gain=True)}


def main():
    answers = KnownAnswers()
    cards = {m: answers.card(m) for m in MEASURES}
    steady = [m for m in MEASURES if abs(cards[m]["crow_added"]["estimate"]) <= MAX_ARTEFACT]
    chosen = (max(steady, key=lambda m: cards[m]["sensitivity"]) if steady
              else min(MEASURES, key=lambda m: abs(cards[m]["crow_added"]["estimate"])))
    report = {"chosen": chosen, "within_limit": steady, "false_alarms_at_0.05": answers.honest(chosen),
              "mixture_outcomes": dict(Counter(r["outcome"] if r["outcome"] != "ok" else
                                               answers.rules.refusal(r["mixed"]) or "measured" for r in answers.mixtures)),
              "candidates": cards}
    (HERE / "settings.json").write_text(json.dumps(report, indent=1))
    for name, card in cards.items():
        print(name, "spread %.3f people %d" % (card["spread_between_people"], card["people"]),
              "sensitivity %.2f" % card["sensitivity"])
        for key in ("full_hush", "half_hush", "crow_added", "plain", "automatic_gain"):
            print("   ", key, {k: np.round(v, 3).tolist() for k, v in card[key].items()})
    print(chosen, report["false_alarms_at_0.05"], report["mixture_outcomes"])


if __name__ == "__main__":
    main()
