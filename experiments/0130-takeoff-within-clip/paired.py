"""The comparison the README declares: caws after a verified event against
caws before it in the same clip, against pretend events in control clips, and
with the change in loudness taken out.

    data/venvs/video-index/bin/python experiments/0130-takeoff-within-clip/paired.py
"""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from scipy.stats import wilcoxon

from candidates import OUT_DIR, Candidates
from coding import HERE, Coded, Codings

PRIMARY = "fwhm_s"
OTHER_MEASURES = ("dur_s", "f0_med_hz", "harmonic_ratio")
REACH_S = 6.0
GUARD_S = 0.5
PRETEND_ROUNDS = 1000
ONE_CALLER = 0.583
FEWEST_UPLOADERS = 20
SEED = 130


@dataclass(frozen=True)
class Rules:
    reach_s: float = REACH_S
    fewest_caws: int = 1
    one_caller: bool = False


class ClipCaws:
    """A clip's whole caws, as arrays."""

    def __init__(self, caws: list[dict]):
        caws = [caw for caw in caws if not caw["touches_edge"]]
        self.onset = np.array([caw["onset"] for caw in caws])
        self.offset = np.array([caw["offset"] for caw in caws])
        self.values = {name: np.array([caw[name] for caw in caws], dtype=float)
                       for name in (PRIMARY, *OTHER_MEASURES, "snr_db", "p_several")}

    def __len__(self) -> int:
        return len(self.onset)

    def change(self, t: float, rules: Rules, others: tuple[float, ...] = ()) -> dict | None:
        """Median after less median before, for every measure, or nothing
        when either side is short of caws."""
        earliest = max([t - rules.reach_s, *(o for o in others if o < t)])
        latest = min([t + rules.reach_s, *(o for o in others if o > t)])
        before = (self.onset >= earliest) & (self.offset <= t - GUARD_S)
        after = (self.onset >= t + GUARD_S) & (self.offset <= latest)
        if before.sum() < rules.fewest_caws or after.sum() < rules.fewest_caws:
            return None
        if rules.one_caller and self.values["p_several"][before | after].max() >= ONE_CALLER:
            return None
        change = {name: float(np.median(values[after]) - np.median(values[before]))
                  for name, values in self.values.items()}
        change["rate"] = float(after.sum() / max(latest - t - GUARD_S, 1e-6)
                               - before.sum() / max(t - GUARD_S - earliest, 1e-6))
        return change


class Evidence:
    """Everything the tests draw on: caws by clip, the index's events by
    clip, the control clips and the loudness slopes fitted inside them."""

    def __init__(self, clips: list[dict] | None = None):
        heard = json.loads((OUT_DIR / "caws.json").read_text())
        self.caws = {key: ClipCaws(row["caws"]) for key, row in heard.items()}
        clips = Candidates.load().clips if clips is None else clips
        self.index_events = {clip["key"]: [moment["t"] for moment in clip["events"]] for clip in clips}
        self.seconds = {clip["key"]: clip["seconds"] for clip in clips}
        self.controls = [clip for clip in clips if not clip["events"] and len(self.caws.get(clip["key"], ()))]
        self.slopes = {name: self._slope(name) for name in (PRIMARY, *OTHER_MEASURES)}

    def _slope(self, name: str) -> float:
        loudness, measure = [], []
        for clip in self.controls:
            caws = self.caws[clip["key"]]
            if len(caws) >= 4:
                loudness.append(caws.values["snr_db"] - caws.values["snr_db"].mean())
                measure.append(caws.values[name] - caws.values[name].mean())
        loudness, measure = np.concatenate(loudness), np.concatenate(measure)
        return float((loudness * measure).sum() / (loudness ** 2).sum())

    def others(self, sheet: Coded) -> tuple[float, ...]:
        return tuple(t for t in self.index_events[sheet.key] if abs(t - sheet.t) > 1e-6)


class Comparison:
    def __init__(self, evidence: Evidence, events: list[Coded], rules: Rules = Rules()):
        self.evidence = evidence
        self.rules = rules
        self.events = events
        self.changes = self._changes()

    def _changes(self) -> dict[str, list[dict]]:
        by_uploader = defaultdict(list)
        for sheet in self.events:
            change = self.evidence.caws[sheet.key].change(sheet.event_t, self.rules, self.evidence.others(sheet))
            if change:
                by_uploader[sheet.uploader].append({**change, "position": sheet.event_t / self.evidence.seconds[sheet.key]})
        return by_uploader

    def per_uploader(self, name: str, adjusted: bool = False) -> np.ndarray:
        slope = self.evidence.slopes[name] if adjusted else 0.0
        return np.array([np.mean([change[name] - slope * change["snr_db"] for change in changes])
                         for changes in self.changes.values()])

    def paired(self, name: str, direction: str, adjusted: bool = False) -> dict:
        deltas = self.per_uploader(name, adjusted)
        if len(deltas) < 6 or not np.any(deltas):
            return {"uploaders": len(deltas), "median": None, "p": None}
        return {"uploaders": len(deltas),
                "median": float(np.median(deltas)),
                "mean": float(np.mean(deltas)),
                "share_below_zero": float((deltas < 0).mean()),
                "interval": self._interval(deltas),
                "p": float(wilcoxon(deltas, alternative=direction).pvalue)}

    def against_drift(self, name: str, direction: str) -> dict:
        """The same change around pretend events in control clips, placed
        where the real ones fell within their clips."""
        observed = self.per_uploader(name)
        positions = [change["position"] for changes in self.changes.values() for change in changes]
        if len(observed) < 6:
            return {"p": None}
        draw = np.random.default_rng(SEED)
        medians = []
        for _ in range(PRETEND_ROUNDS):
            by_uploader = defaultdict(list)
            for clip in self.evidence.controls:
                t = draw.choice(positions) * clip["seconds"]
                change = self.evidence.caws[clip["key"]].change(t, self.rules)
                if change:
                    by_uploader[clip["uploader"]].append(change[name])
            medians.append(np.median([np.mean(values) for values in by_uploader.values()]))
        medians = np.array(medians)
        beyond = (medians <= np.median(observed)) if direction == "less" else (medians >= np.median(observed))
        return {"pretend_median": float(np.median(medians)),
                "pretend_uploaders": len(by_uploader),
                "p": float((1 + beyond.sum()) / (1 + PRETEND_ROUNDS))}

    def loudness_change(self) -> float | None:
        deltas = self.per_uploader("snr_db")
        return float(np.median(deltas)) if len(deltas) else None

    @staticmethod
    def _interval(deltas: np.ndarray) -> list[float]:
        draw = np.random.default_rng(SEED)
        medians = [np.median(draw.choice(deltas, len(deltas))) for _ in range(2000)]
        return [float(np.quantile(medians, 0.025)), float(np.quantile(medians, 0.975))]


class Report:
    def __init__(self, codings: Codings | None = None, evidence: Evidence | None = None):
        self.codings = codings or Codings.load()
        self.evidence = evidence or Evidence()

    def three_tests(self, kind: str, direction: str, rules: Rules = Rules(), events=None) -> dict:
        events = self.codings.verified(kind) if events is None else events
        comparison = Comparison(self.evidence, events, rules)
        tests = {"events_verified": len(events),
                 "events_with_caws_both_sides": sum(len(changes) for changes in comparison.changes.values()),
                 "loudness_change_db": comparison.loudness_change(),
                 "paired": comparison.paired(PRIMARY, direction),
                 "against_drift": comparison.against_drift(PRIMARY, direction),
                 "loudness_out": comparison.paired(PRIMARY, direction, adjusted=True)}
        tests["verdict"] = self._verdict(tests)
        return tests

    @staticmethod
    def _verdict(tests: dict) -> str:
        passed = [tests[name]["p"] is not None and tests[name]["p"] < 0.05
                  for name in ("paired", "against_drift", "loudness_out")]
        if tests["paired"]["uploaders"] < FEWEST_UPLOADERS:
            return "underpowered"
        if all(passed):
            return "changes at the event"
        return "explained by distance" if passed[0] and passed[1] else "null"

    def other_measures(self) -> dict:
        comparison = Comparison(self.evidence, self.codings.verified("takeoff"))
        rows = {name: {"paired": comparison.paired(name, "two-sided"),
                       "loudness_out": comparison.paired(name, "two-sided", adjusted=True),
                       "slope_per_db": self.evidence.slopes[name]} for name in OTHER_MEASURES}
        ranked = sorted((name for name in rows if rows[name]["paired"]["p"] is not None),
                        key=lambda name: rows[name]["paired"]["p"])
        worst = 0.0
        for place, name in enumerate(ranked):
            worst = max(worst, min(1.0, rows[name]["paired"]["p"] * (len(ranked) - place)))
            rows[name]["paired"]["p_holm"] = worst
        return rows

    def candidates_checked(self) -> dict:
        sheets = self.codings.sheets
        checked = {kind: {"sheets": len(of), "verified": sum(sheet.verified == kind for sheet in of),
                          "both_coders_saw_it": sum(sheet.agreed and sheet.a["event"] == kind for sheet in of)}
                   for kind in ("takeoff", "landing") if (of := self.codings.of_kind(kind))}
        decoys = self.codings.of_kind("decoy")
        checked["decoy"] = {"sheets": len(decoys), "either_coder_called_an_event": sum(s.called_event for s in decoys)}
        checked["coders_agree_on_event"] = float(np.mean([sheet.agreed for sheet in sheets]))
        return checked

    def rate(self) -> dict:
        comparison = Comparison(self.evidence, self.codings.verified("takeoff"))
        return comparison.paired("rate", "two-sided")

    def all(self) -> dict:
        takeoffs = self.codings.verified("takeoff")
        return {
            "loudness_slope_ms_per_db": self.evidence.slopes[PRIMARY] * 1000,
            "control_clips_with_caws": len(self.evidence.controls),
            "primary_takeoff": self.three_tests("takeoff", "less"),
            "s1_landing": self.three_tests("landing", "greater"),
            "s2_other_measures": self.other_measures(),
            "s3_one_bird": self.three_tests("takeoff", "less", Rules(one_caller=True),
                                            [sheet for sheet in takeoffs if sheet.one_bird]),
            "s4_candidates": self.candidates_checked(),
            "s5_windows": {"3 s": self.three_tests("takeoff", "less", Rules(reach_s=3.0)),
                           "10 s": self.three_tests("takeoff", "less", Rules(reach_s=10.0)),
                           "two caws a side": self.three_tests("takeoff", "less", Rules(fewest_caws=2))},
            "s6_rate_per_s": self.rate(),
        }


if __name__ == "__main__":
    results = Report().all()
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps(results, indent=1))
