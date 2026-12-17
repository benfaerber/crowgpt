"""From the change series to each bird's response, and from responses to what
the listeners must have done.

A bird's response is the log of its movement after the moment over its movement
before it, less the same thing averaged over quiet moments. At most one bird in
view is the caller, so the average over N birds holds one caller's share, 1/N,
and the rest is the listeners'.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace

import numpy as np

from motion import SHOT
from paths import OUT_DIR, in_development, load, seen_before_plan


@dataclass(frozen=True)
class Settings:
    before: tuple[float, float] = (-1.5, -0.3)
    after: tuple[float, float] = (0.1, 1.6)
    floor: float = 0.5
    shown: float = 0.95
    most_travel: float = 0.6
    min_corvid_alone: float = 0.1


class Series:
    """When each value of a change series happened: halfway across its lag."""

    SECONDS = (np.arange(SHOT.frames) - SHOT.lag / 2) / SHOT.fps - SHOT.before_s

    @classmethod
    def mean(cls, change: list[float], span: tuple[float, float]) -> float:
        values = np.array(change[:SHOT.frames])
        inside = (cls.SECONDS[:len(values)] >= span[0]) & (cls.SECONDS[:len(values)] <= span[1]) & (values >= 0)
        return float(values[inside].mean())


@dataclass
class Event:
    id: str
    person: str
    clip: str
    kind: str
    responses: np.ndarray
    phantoms: np.ndarray
    call: dict
    heard: dict

    @property
    def birds(self) -> int:
        return len(self.responses)


class Reposts:
    """Uploaders who posted the same sound count as one person, and only the
    first copy of the moment is kept."""

    def __init__(self, moments: dict, twins: list):
        self.parent = {}
        self.copies = set()
        for one, other, _ in twins:
            if one in moments and other in moments:
                self.copies.add(other)
                self._join(moments[other]["uploader"], moments[one]["uploader"])

    def _join(self, uploader: str, with_uploader: str):
        child, root = self.person(uploader), self.person(with_uploader)
        if child != root:
            self.parent[child] = root

    def person(self, uploader: str) -> str:
        while uploader in self.parent:
            uploader = self.parent[uploader]
        return uploader


class Gallery:
    """Every measured moment that passes the gates."""

    def __init__(self, settings: Settings = Settings(), rows: dict | None = None):
        self.settings = settings
        self.moments = {moment["id"]: moment for moment in load("moments.json")}
        self.heard = load("calls.json") if (OUT_DIR / "calls.json").exists() else {}
        self.reposts = Reposts(self.moments, load("twins.json"))
        self.rows = rows if rows is not None else self.read()
        self.lost = {}

    @staticmethod
    def read() -> dict:
        return {row["id"]: row for row in map(json.loads, (OUT_DIR / "motion.jsonl").open())}

    def develops(self, person: str) -> bool:
        """A person is in the development half if any account of theirs is."""
        accounts = {person} | {m["uploader"] for m in self.moments.values() if self.reposts.person(m["uploader"]) == person}
        return any(account in seen_before_plan() for account in accounts) or in_development(person)

    def with_settings(self, **changes) -> "Gallery":
        return Gallery(replace(self.settings, **changes), self.rows)

    def events(self, kind: str) -> list[Event]:
        events = []
        for name, row in self.rows.items():
            moment = self.moments.get(name)
            if moment is None or moment["kind"] != kind:
                continue
            event, reason = self._event(moment, row)
            self.lost[kind, reason] = self.lost.get((kind, reason), 0) + 1
            if event:
                events.append(event)
        return events

    def _event(self, moment: dict, row: dict):
        settings = self.settings
        if row["status"] != "measured":
            return None, row["status"]
        if sum(row["camera"]) > settings.most_travel:
            return None, "camera travelled"
        if moment["id"] in self.reposts.copies:
            return None, "repost"
        heard = self.heard.get(moment["id"], {})
        if moment["kind"] == "call" and heard.get("corvid_alone", 0) < settings.min_corvid_alone:
            return None, "not a crow alone"
        pairs = [(bird, ghost) for bird, ghost in zip(row["birds"], row["phantoms"]) if bird["shown"] >= settings.shown]
        if not pairs:
            return None, "no bird stays in frame"
        birds = np.array([self._response(bird) for bird, _ in pairs])
        ghosts = np.array([self._response(ghost) if ghost and ghost["shown"] >= settings.shown else np.nan for _, ghost in pairs])
        return Event(moment["id"], self.reposts.person(moment["uploader"]), moment["clip"], moment["kind"], birds, ghosts,
                     moment["call"], heard), "kept"

    def _response(self, reading: dict) -> float:
        after, before = (Series.mean(reading["change"], span) for span in (self.settings.after, self.settings.before))
        return float(np.log((after + self.settings.floor) / (before + self.settings.floor)))


class People:
    """One row a person: averages over that person's moments. Someone whose
    moments hold more birds is known better and counts for more, up to a limit
    set by how much people differ."""

    BETWEEN = 0.15
    WITHIN = 0.5

    def __init__(self, events: list[Event], read):
        rows, birds = {}, {}
        for event in events:
            value = read(event)
            if np.all(np.isfinite(value)):
                rows.setdefault(event.person, []).append(value)
                birds[event.person] = birds.get(event.person, 0) + event.birds
        self.names = sorted(rows)
        self.table = np.array([np.mean(rows[name], axis=0) for name in self.names], dtype=float)
        self.weight = np.array([1 / (self.BETWEEN ** 2 + self.WITHIN ** 2 / birds[name]) for name in self.names])

    def __len__(self):
        return len(self.names)

    def mean(self) -> np.ndarray:
        return self.weight @ self.table / self.weight.sum()

    def redraws(self, times: int, random) -> np.ndarray:
        """Person-resampled means, one row a redraw."""
        drawn = random.multinomial(len(self), np.full(len(self), 1 / len(self)), size=times) * self.weight
        return drawn @ self.table / drawn.sum(axis=1, keepdims=True)


@dataclass
class Estimate:
    value: float
    low: float
    high: float
    p: float
    people: int

    @classmethod
    def of(cls, value: float, redraws: np.ndarray, people: int) -> "Estimate":
        low, high = np.quantile(redraws, [0.025, 0.975])
        tail = min((redraws <= 0).mean(), (redraws >= 0).mean())
        return cls(*(round(float(v), 4) for v in (value, low, high, min(1.0, 2 * tail + 1 / len(redraws)))), people)

    @property
    def clear(self) -> bool:
        return self.low > 0 or self.high < 0

    def __str__(self):
        return f"{self.value:+.3f} [{self.low:+.3f}, {self.high:+.3f}] p={self.p:.4f} n={self.people}"


class Reading:
    """What to take from a moment: one number for its birds, or its phantoms."""

    @staticmethod
    def birds(event: Event) -> float:
        return float(event.responses.mean())

    @staticmethod
    def phantoms(event: Event) -> float:
        return float(np.nanmean(event.phantoms)) if np.isfinite(event.phantoms).any() else np.nan

    @staticmethod
    def beyond_phantoms(event: Event) -> float:
        both = event.responses - event.phantoms
        return float(np.nanmean(both)) if np.isfinite(both).any() else np.nan

    @staticmethod
    def without_top(event: Event) -> float:
        return float(np.sort(event.responses)[:-1].mean())

    @staticmethod
    def without_bottom(event: Event) -> float:
        return float(np.sort(event.responses)[1:].mean())


class Reckoning:
    """Splits the birds' average change into a lone caller's share and the
    listeners', everything measured against quiet moments with as many birds."""

    DRAWS = 10000

    def __init__(self, calls: list[Event], quiet: list[Event], loners: list[Event] | None = None, seed: int = 320):
        self.calls = [event for event in calls if event.birds >= 2]
        self.quiet = [event for event in quiet if event.birds >= 2]
        self.lone_calls = [event for event in (calls if loners is None else loners) if event.birds == 1]
        self.lone_quiet = [event for event in quiet if event.birds == 1]
        self.seed = seed

    def change(self, read=Reading.birds, against=None) -> Estimate:
        """Average change over the birds in view, caller included."""
        value, redraws, people = self._contrast(self.calls, self.quiet, read, against or read)
        return Estimate.of(value, redraws, people)

    def caller(self, read=Reading.birds) -> Estimate:
        value, redraws, people = self._contrast(self.lone_calls, self.lone_quiet, read, read)
        return Estimate.of(value, redraws, people)

    def listeners(self, read=Reading.birds, caller_times: float = 1.0) -> Estimate:
        random = np.random.default_rng(self.seed)
        birds = People(self.calls, lambda e: np.array([read(e), 1 / e.birds]))
        usual = People(self.quiet, lambda e: np.array([read(e)]))
        value, drawn, _ = self._contrast(self.lone_calls, self.lone_quiet, read, read)
        mean, share = birds.redraws(self.DRAWS, random).T
        resting = usual.redraws(self.DRAWS, random)[:, 0]
        point = birds.mean()
        return Estimate.of(self._left(point[0] - float(usual.mean()[0]), point[1], value * caller_times),
                           self._left(mean - resting, share, drawn * caller_times), len(birds))

    def tipping_point(self, read=Reading.birds) -> float:
        """The change one caller would need for the listeners to have done nothing."""
        share = People(self.calls, lambda e: np.array([1 / e.birds])).mean()[0]
        return round(self.change(read).value / float(share), 3)

    def _contrast(self, calls, quiet, read, against):
        random = np.random.default_rng(self.seed + 1)
        called = People(calls, lambda e: np.array([read(e)]))
        usual = People(quiet, lambda e: np.array([against(e)]))
        redraws = called.redraws(self.DRAWS, random)[:, 0] - usual.redraws(self.DRAWS, random)[:, 0]
        return float(called.mean()[0] - usual.mean()[0]), redraws, len(called)

    @staticmethod
    def _left(mean, share, caller):
        return (mean - share * caller) / (1 - share)
