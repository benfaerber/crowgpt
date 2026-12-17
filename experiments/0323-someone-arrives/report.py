"""Everything the README reports, from the frozen marks and the calls heard
around them."""

from __future__ import annotations

import json
from collections import defaultdict

import numpy as np

from compare import MEASURES, PERSON, Contrast, Controls, Listened, holm, shift
from moments import HERE, OUT_DIR
from marks import Marks

FEWEST_PEOPLE, LEAST_SHIFT = 40, 0.10
PROFILE_S = 1.0


class Loudness:
    """How much a measure moves per dB inside control moments."""

    def __init__(self, controls: Controls):
        self.controls = controls

    def slope(self, name: str) -> float:
        loud, value = [], []
        for row in self.controls.rows:
            if len(row.row["calls"]) >= 4:
                db = np.array([c["db"] for c in row.row["calls"]])
                of = np.array([c[name] for c in row.row["calls"]], dtype=float)
                loud.append(db - db.mean())
                value.append(of - of.mean())
        loud, value = np.concatenate(loud), np.concatenate(value)
        return float((loud * value).sum() / (loud ** 2).sum())


class LevelFall:
    """Not in the plan. Asked after calls came out quieter once a bird had
    arrived: is it the recording, a few people, or the caller?"""

    FEW_S = 4.5

    def __init__(self, events: list[Listened], controls: Controls):
        self.events, self.controls = events, controls.keep(lambda row: row.before and row.after)

    def all(self) -> dict:
        change = lambda e: e.change("db")  # noqa: E731
        enough = lambda e: min(e.before, e.after) >= 2  # noqa: E731
        subsets = {
            "first half of people": lambda e: int(e.uploader, 16) % 2 == 0,
            "second half of people": lambda e: int(e.uploader, 16) % 2 == 1,
            "newcomer flew in": lambda e: e.row["how"] == "flew",
            "newcomer walked in": lambda e: e.row["how"] == "walked",
            "no food or person seen": lambda e: not e.row["lure"],
            "no person heard": lambda e: e.person < PERSON}
        return {name: Contrast.of([e for e in self.events if test(e)], self.controls, change).result()
                for name, test in subsets.items()} | {
            "two calls or more each side": Contrast.of([e for e in self.events if enough(e)], self.controls.keep(enough), change).result(),
            "above that side's background": self._of(self.above_background),
            "loudest call each side": self._of(self.loudest),
            "same clip": Contrast.of(self.events, self.controls, change, same_clip=True).result(),
            "within the seconds before": self._of(lambda e: self.within(e, after=False)),
            "within the seconds after": self._of(lambda e: self.within(e, after=True))}

    def _of(self, read) -> dict:
        return Contrast.of(self.events, self.controls, read).result()

    @staticmethod
    def above_background(e: Listened) -> float | None:
        return None if e.change("db") is None else e.change("db") - e.floor_rise

    @staticmethod
    def loudest(e: Listened) -> float | None:
        return float(e.side("db", True).max() - e.side("db", False).max()) if e.before and e.after else None

    def within(self, e: Listened, after: bool) -> float | None:
        """Later less earlier calls on one side of the moment."""
        onset, level = e.side("onset", after), e.side("db", after)
        cut = self.FEW_S if after else -self.FEW_S
        early, late = level[onset < cut], level[onset >= cut]
        return float(np.median(late) - np.median(early)) if len(early) and len(late) else None


class Report:
    def __init__(self):
        self.controls = Controls.load(spoiled=Marks().spoiled())
        heard = [Listened(row) for row in json.loads((OUT_DIR / "events-heard.json").read_text())]
        self.arrivals = [e for e in heard if e.row["kind"] == "arrival"]
        self.raptors = [e for e in heard if e.row["kind"] == "raptor"]
        self.heard = [e for e in self.arrivals if e.total >= 2]

    def all(self) -> dict:
        primary = Contrast.of(self.heard, self.controls, shift).result()
        return {"marks": Marks().summary(),
                "arrivals_verified": len(self.arrivals),
                "arrivals_with_calls": len(self.heard),
                "arrivals_with_calls_both_sides": sum(bool(e.before and e.after) for e in self.heard),
                "primary_shift": primary | {"verdict": self.verdict(primary)},
                "same_clip": Contrast.of(self.heard, self.controls, shift, same_clip=True).result(),
                "halves": self.halves(),
                "checks": self.checks(),
                "background_rise_db": Contrast.of(self.heard, self.controls, lambda e: e.floor_rise).result(),
                "approach": Contrast.of(self.heard, self.controls, lambda e: e.approach).result(),
                "sound_of_calls": self.sounds(),
                "exploratory_level": LevelFall(self.heard, self.controls).all(),
                "raptors": self.raptor_entries(),
                "profile_calls_per_s": self.profile()}

    @staticmethod
    def verdict(result: dict) -> str:
        if result["people"] < FEWEST_PEOPLE:
            return "underpowered"
        passed = result["p"] < 0.05 and abs(result["difference"]) >= LEAST_SHIFT and np.prod(result["interval"]) > 0
        if not passed:
            return "null"
        return "more calling after" if result["difference"] > 0 else "less calling after"

    def halves(self) -> dict:
        return {str(half): Contrast.of([e for e in self.heard if int(e.uploader, 16) % 2 == half], self.controls, shift).result()
                for half in (0, 1)}

    def checks(self) -> dict:
        quiet = lambda row: row.person < PERSON  # noqa: E731
        by_window = Controls([Listened({**row.row, "calls": row.row["calls_by_window"]}) for row in self.controls.rows])
        by_window = by_window.keep(lambda row: row.total >= 2)
        window_events = [Listened({**e.row, "calls": e.row["calls_by_window"]}) for e in self.arrivals]
        return {
            "no person heard": Contrast.of([e for e in self.heard if quiet(e)], self.controls.keep(quiet), shift).result(),
            "no food or person seen": self._where(lambda e: not e.row["lure"]),
            "one bird joined by another": self._where(lambda e: e.row["before"] == 1),
            "newcomer flew in": self._where(lambda e: e.row["how"] == "flew"),
            "calls on both sides": Contrast.of([e for e in self.heard if e.before and e.after],
                                              self.controls.keep(lambda r: r.before and r.after), shift).result(),
            "background no louder": Contrast.of([e for e in self.heard if e.floor_rise < 1], self.controls.keep(lambda r: r.floor_rise < 1), shift).result(),
            "window-level counter": Contrast.of([e for e in window_events if e.total >= 2], by_window, shift).result()}

    def _where(self, test) -> dict:
        return Contrast.of([e for e in self.heard if test(e)], self.controls, shift).result()

    def sounds(self) -> dict:
        both = self.controls.keep(lambda row: row.before and row.after)
        loudness = Loudness(both)
        plain = {label: Contrast.of(self.heard, both, lambda e, n=name: e.change(n)).result() for label, name in MEASURES.items()}
        holm(plain)
        for label, name in MEASURES.items():
            if name == "db":
                continue
            slope = loudness.slope(name)

            def levelled(e, n=name, s=slope):
                return None if e.change(n) is None else e.change(n) - s * e.change("db")
            plain[label]["per_db"] = slope
            plain[label]["loudness_out"] = Contrast.of(self.heard, both, levelled).result()
        return plain

    def raptor_entries(self) -> dict:
        rows = [{"before": e.before, "after": e.after, "reach": e.reach} for e in self.raptors]
        with_calls = [e for e in self.raptors if e.total >= 2]
        return {"verified_and_heard": len(rows), "with_calls": len(with_calls), "counts": rows,
                "shift": Contrast.of(with_calls, self.controls, shift).result()}

    def profile(self) -> dict:
        full = lambda rows: [r for r in rows if r.reach == 9.0]  # noqa: E731
        matched = []
        for event in full(self.heard):
            matched += self.controls.like(event, lambda r: r if r.reach == 9.0 else None)
        return {"seconds": list(range(-9, 9)), "arrivals": self._rates(full(self.heard)), "matched": self._rates(matched)}

    @staticmethod
    def _rates(rows: list[Listened]) -> list[float]:
        by = defaultdict(list)
        for row in rows:
            onsets = [c["onset"] for c in row.row["calls"]]
            by[row.uploader].append(np.histogram(onsets, bins=np.arange(-9, 9.5, PROFILE_S))[0])
        return np.round(np.mean([np.mean(v, axis=0) for v in by.values()], axis=0), 3).tolist() if by else []
