"""Turn measured moments into one number per moment: how songbird activity changed."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace

import numpy as np
from corpus import HERE, Corpus
from moments import CAW, GUARD_S, Moment

MAX_FLOOR_SHIFT_DB = 6.0
WINDOWS = {3.0: (0,), 6.0: (0, 1, 2), 9.0: (0, 1, 2, 3, 4)}
MEASURES = ("named", "busy", "notes")


class Names:
    """Songbird names that clean caws set off are not evidence of a songbird."""

    def __init__(self):
        confused = json.loads((HERE / "alarm_head.json").read_text())["confused"]["share"]
        self.common = Corpus().species.common
        self.ignored = {i for i, n in enumerate(self.common) if n in confused}

    def best(self, window: dict) -> float:
        return max((c for s, c in window["songbirds"].items() if s not in self.ignored), default=0.0)


@dataclass(frozen=True)
class Rules:
    """Which moments count. Every rule treats before and after alike."""

    names: Names = field(repr=False)
    span: float = 6.0
    crow_free: float = 0.1
    present: float = 0.25

    def but(self, **changes) -> "Rules":
        return replace(self, **changes)

    def sides(self, moment: Moment) -> dict[str, list[dict]] | None:
        wanted = {side: [(side, k) for k in WINDOWS[self.span]] for side in ("before", "after")}
        if any(key not in moment.windows for keys in wanted.values() for key in keys):
            return None
        return {side: [moment.windows[key] for key in keys] for side, keys in wanted.items()}

    def refusal(self, moment: Moment) -> str | None:
        sides = self.sides(moment)
        if sides is None:
            return "too near an end"
        if moment.facts.get("joined"):
            return "joined or silent"
        if abs(moment.facts["floor_after"][0] - moment.facts["floor_before"][0]) > MAX_FLOOR_SHIFT_DB:
            return "background moved"
        if max(w["corvus"] for side in sides.values() for w in side) >= self.crow_free or self.stray_caw(moment):
            return "crow in the quiet part"
        if max(self.names.best(w) for side in sides.values() for w in side) < self.present:
            return "no songbird"
        return None

    def stray_caw(self, moment: Moment) -> bool:
        caws = moment.caws[moment.caws[:, 5] >= CAW]
        before = (caws[:, 1] > moment.on - GUARD_S - self.span) & (caws[:, 0] < moment.on - 1e-6)
        after = (caws[:, 0] < moment.off + GUARD_S + self.span) & (caws[:, 1] > moment.off + 1e-6)
        during = moment.kind == "free" and bool(((caws[:, 2] >= moment.on) & (caws[:, 2] <= moment.off)).any())
        return bool(before.any() or after.any() or during)

    def activity(self, moment: Moment, measure: str) -> tuple[float, float]:
        if measure == "named":
            sides = self.sides(moment)
            before, after = (float(np.mean([self.names.best(w) for w in sides[s]])) for s in ("before", "after"))
            return before, after
        return moment.song["before", self.span][measure], moment.song["after", self.span][measure]

    def change(self, moment: Moment, measure: str) -> float:
        before, after = self.activity(moment, measure)
        return (after - before) / (after + before) if after + before > 0 else float("nan")


def by_person(moments: list[Moment], values: list[float]) -> dict[str, float]:
    people: dict[str, list[float]] = {}
    for moment, value in zip(moments, values):
        if np.isfinite(value):
            people.setdefault(moment.who, []).append(value)
    return {who: float(np.mean(v)) for who, v in people.items()}


class Contrast:
    """Mean over people at bouts less mean over people at call-free moments, people resampled whole."""

    def __init__(self, bouts: dict[str, float], free: dict[str, float], seed: int = 322, draws: int = 10_000):
        self.people = sorted(set(bouts) | set(free))
        self.bouts = np.array([bouts.get(p, np.nan) for p in self.people])
        self.free = np.array([free.get(p, np.nan) for p in self.people])
        self.rng, self.draws = np.random.default_rng(seed), draws

    def sample(self) -> np.ndarray:
        out = np.empty(self.draws)
        for start in range(0, self.draws, 500):
            pick = self.rng.integers(0, len(self.people), (min(500, self.draws - start), len(self.people)))
            out[start:start + len(pick)] = np.nanmean(self.bouts[pick], axis=1) - np.nanmean(self.free[pick], axis=1)
        return out

    def report(self) -> dict:
        return summary(float(np.nanmean(self.bouts) - np.nanmean(self.free)), self.sample()) | {
            "at_bouts": float(np.nanmean(self.bouts)), "at_call_free": float(np.nanmean(self.free)),
            "people_with_bouts": int(np.isfinite(self.bouts).sum()), "people_with_call_free": int(np.isfinite(self.free).sum())}

    def paired(self) -> dict:
        both = np.isfinite(self.bouts) & np.isfinite(self.free)
        gap = (self.bouts - self.free)[both]
        return one_sample(gap, self.rng, self.draws)


def one_sample(values: np.ndarray, rng: np.random.Generator, draws: int = 10_000) -> dict:
    boot = values[rng.integers(0, len(values), (draws, len(values)))].mean(1)
    return summary(float(values.mean()), boot) | {"people": len(values)}


def summary(estimate: float, boot: np.ndarray) -> dict:
    tail = min((boot <= 0).mean(), (boot >= 0).mean())
    return {"estimate": estimate, "interval": [float(v) for v in np.percentile(boot, [2.5, 97.5])],
            "p": float(min(1.0, max(2 * tail, 2 / len(boot)))), "se": float(boot.std())}
