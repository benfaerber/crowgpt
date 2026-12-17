"""The audit's own reading of the cached measurements. It shares no code with
`reactions.py` or `run.py`; only the frames, boxes and call times are theirs."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
CACHE = REPO / "data" / "experiments" / "0320-do-listeners-react"
CLIPS = REPO / "data" / "experiments" / "0129-dense-video-index" / "manifest.json"
FRAME_TIMES = (np.arange(125) - 1.5) / 25 - 2
FIRST, USUAL = (0.1, 0.9), (-1.5, -0.3)


def cached(name: str):
    return json.loads((CACHE / name).read_text())


def movement(change: list[float], window: tuple[float, float]) -> float:
    values = np.array(change[:125])
    times = FRAME_TIMES[:len(values)]
    return float(values[(times >= window[0]) & (times <= window[1]) & (values >= 0)].mean()) + 0.5


@dataclass
class Moment:
    id: str
    kind: str
    person: str
    clip: str
    develops: bool
    counted: int
    other_boxes: int
    camera: float
    rise_db: float
    species: str
    birds: list[dict]
    patches: list[dict | None]
    after: tuple[float, float]
    before: tuple[float, float]
    bird: np.ndarray = field(init=False)
    patch: np.ndarray = field(init=False)

    def __post_init__(self):
        self.bird = np.array([self._response(bird) for bird in self.birds])
        self.patch = np.array([self._response(patch) for patch in self.patches])

    def _response(self, region: dict | None) -> float:
        if not region or region["shown"] < 0.95:
            return np.nan
        return float(np.log(movement(region["change"], self.after) / movement(region["change"], self.before)))

    @property
    def company(self) -> bool:
        return len(self.birds) >= 2

    @property
    def truly_alone(self) -> bool:
        return self.counted == 1 and self.other_boxes == 0

    def level(self, window) -> float:
        return float(np.mean([np.log(movement(bird["change"], window)) for bird in self.birds]))


class Cache:
    def __init__(self):
        self.moments = {row["id"]: row for row in cached("moments.json")}
        self.heard = cached("calls.json")
        self.seen = set(cached("seen_before_plan.json")["uploaders"])
        self.films = [json.loads(line) for line in (CACHE / "motion.jsonl").open()]
        self.copies, self.same_as = set(), {}
        for first, copy, _ in cached("twins.json"):
            if first in self.moments and copy in self.moments:
                self.copies.add(copy)
                one, other = (self.person(self.moments[name]["uploader"]) for name in (first, copy))
                if one != other:
                    self.same_as[other] = one
        self.accounts = defaultdict(set)
        for row in self.moments.values():
            self.accounts[self.person(row["uploader"])].add(row["uploader"])

    def person(self, account: str) -> str:
        while account in self.same_as:
            account = self.same_as[account]
        return account

    def develops(self, person: str) -> bool:
        digest = int(hashlib.sha256(f"0320:{person}".encode()).hexdigest(), 16)
        return digest % 4 == 0 or bool(self.accounts[person] & self.seen)

    def read(self, after=FIRST, before=USUAL) -> list[Moment]:
        return [moment for moment in (self._moment(film, after, before) for film in self.films) if moment]

    def _moment(self, film: dict, after, before) -> Moment | None:
        row, heard = self.moments[film["id"]], self.heard.get(film["id"], {})
        if film["status"] != "measured" or sum(film["camera"]) > 0.6 or film["id"] in self.copies:
            return None
        if row["kind"] == "call" and heard["corvid_alone"] < 0.1:
            return None
        kept = [i for i, bird in enumerate(film["birds"]) if bird["shown"] >= 0.95]
        if not kept:
            return None
        person = self.person(row["uploader"])
        return Moment(film["id"], row["kind"], person, row["clip"], self.develops(person), len(row["birds"]),
                      len(row["others"]), sum(film["camera"]), row["call"].get("rise_db", 0), heard.get("species", ""),
                      [film["birds"][i] for i in kept], [film["phantoms"][i] for i in kept], after, before)


def of_birds(moment: Moment) -> float:
    return float(moment.bird.mean())


def of_patches(moment: Moment) -> float:
    return float(np.nanmean(moment.patch)) if np.isfinite(moment.patch).any() else np.nan


def beyond_patches(moment: Moment) -> float:
    gap = moment.bird - moment.patch
    return float(np.nanmean(gap)) if np.isfinite(gap).any() else np.nan


class People:
    """Weighted person means with a bootstrap that draws people one by one."""

    def __init__(self, moments: list[Moment], read):
        rows, birds = defaultdict(list), Counter()
        for moment in moments:
            value = np.atleast_1d(read(moment)).astype(float)
            if np.isfinite(value).all():
                rows[moment.person].append(value)
                birds[moment.person] += len(moment.birds)
        names = sorted(rows)
        self.table = np.array([np.mean(rows[name], axis=0) for name in names])
        self.weight = np.array([1 / (0.15 ** 2 + 0.5 ** 2 / birds[name]) for name in names])

    def __len__(self):
        return len(self.table)

    def mean(self) -> np.ndarray:
        return self.weight @ self.table / self.weight.sum()

    def redraws(self, random, times: int) -> np.ndarray:
        drawn = random.integers(len(self), size=(times, len(self)))
        weight = self.weight[drawn]
        return (weight[..., None] * self.table[drawn]).sum(axis=1) / weight.sum(axis=1)[:, None]


@dataclass
class Figure:
    value: float
    low: float
    high: float
    error: float
    p: float
    people: int

    @classmethod
    def of(cls, value, redraws, people) -> "Figure":
        low, high = np.quantile(redraws, [0.025, 0.975])
        p = 2 * min((redraws <= 0).mean(), (redraws >= 0).mean())
        return cls(*(round(float(v), 3) for v in (value, low, high, redraws.std(), p)), people)

    def __str__(self):
        return f"{self.value:+.3f} [{self.low:+.3f}, {self.high:+.3f}] p={self.p:.3f} n={self.people}"


class Account:
    """What the birds in company did, what a lone caller does, and what is left
    for the listeners."""

    def __init__(self, calls, quiet, read=of_birds, lone=lambda m: len(m.birds) == 1,
                 share=lambda m: 1 / len(m.birds), seed: int = 1, draws: int = 10000):
        random = np.random.default_rng(seed)
        sides = [People([m for m in calls if m.company], lambda m: [read(m), share(m)]),
                 People([m for m in quiet if m.company], read),
                 People([m for m in calls if lone(m)], read), People([m for m in quiet if lone(m)], read)]
        points = [side.mean() for side in sides]
        redraws = [side.redraws(random, draws).T for side in sides]
        self.listeners = Figure.of(self._left(*points), self._left(*redraws), len(sides[0]))
        self.everyone = Figure.of(points[0][0] - points[1][0], redraws[0][0] - redraws[1][0], len(sides[0]))
        self.lone = Figure.of(points[2][0] - points[3][0], redraws[2][0] - redraws[3][0], len(sides[2]))

    @staticmethod
    def _left(company, resting, caller, caller_resting):
        mean, share = company
        return (mean - resting[0] - share * (caller[0] - caller_resting[0])) / (1 - share)
