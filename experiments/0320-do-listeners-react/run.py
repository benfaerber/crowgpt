"""Scores the question. The development half chooses the window; the held-out
half is scored once with whatever `chosen.json` says.

    PY=data/experiments/0320-do-listeners-react/venv/bin/python
    $PY experiments/0320-do-listeners-react/run.py choose
    $PY experiments/0320-do-listeners-react/run.py score
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, replace

import numpy as np

from paths import HERE, load, save
from reactions import Event, Gallery, People, Reading, Reckoning, Series, Settings

WINDOWS = {"first": (0.1, 0.9), "second and a half": (0.1, 1.6), "later": (0.3, 2.3)}
SMALLEST = 0.10
TOO_WIDE = 0.30
BINS = np.round(np.arange(-1.9, 2.9, 0.2), 1)


class Halves:
    """Calls from one half of the people; quiet moments from everyone, since
    they say nothing about calls."""

    def __init__(self, settings: Settings, rows: dict):
        self.gallery = Gallery(settings, rows)
        self.quiet = self.gallery.events("quiet")
        self.calls = self.gallery.events("call")
        self.development = {event.person for event in self.calls if self.gallery.develops(event.person)}

    def book(self, development: bool | None = None, keep=lambda event: True) -> Reckoning:
        """Loners come from the same half; `None` takes everybody."""
        calls = [event for event in self.calls
                 if (development is None or (event.person in self.development) == development) and keep(event)]
        return Reckoning(calls, self.quiet)


class TimeCourse:
    """Movement in fifth-of-a-second steps against the same birds' own baseline."""

    def __init__(self, halves: Halves, kind_rows: dict):
        self.rows = kind_rows
        self.floor = halves.gallery.settings.floor
        self.before = halves.gallery.settings.before

    def of(self, events: list[Event], which: str = "birds") -> list[float]:
        people = {}
        for event in events:
            readings = [row for row in self.rows[event.id][which] if row and row["shown"] >= 0.95]
            if readings:
                people.setdefault(event.person, []).append(np.mean([self._steps(row["change"]) for row in readings], axis=0))
        return np.nanmean([np.mean(steps, axis=0) for steps in people.values()], axis=0)

    def _steps(self, change) -> np.ndarray:
        base = np.log(Series.mean(change, self.before) + self.floor)
        return np.array([np.log(Series.mean(change, (step, step + 0.2)) + self.floor) - base for step in BINS])


class Difference:
    """Two kinds of call compared, person by person, caller's share included in both."""

    def __init__(self, events: list[Event], read, split, seed: int = 321):
        self.random = np.random.default_rng(seed)
        self.sides = [self._people([e for e in events if split(e) is side], read) for side in (True, False)]

    @staticmethod
    def _people(events, read) -> dict:
        people = {}
        for event in events:
            value = read(event)
            if np.isfinite(value):
                people.setdefault(event.person, []).append(value)
        return {name: float(np.mean(values)) for name, values in people.items()}

    def estimate(self, draws: int = 10000) -> dict:
        names = sorted(set(self.sides[0]) | set(self.sides[1]))
        table = np.array([[side.get(name, np.nan) for name in names] for side in self.sides])
        present = np.isfinite(table)
        counts = self.random.multinomial(len(names), np.full(len(names), 1 / len(names)), size=draws)
        means = [counts @ np.where(here, row, 0) / np.maximum(counts @ here, 1) for row, here in zip(table, present)]
        gap = means[0] - means[1]
        low, high = np.quantile(gap, [0.025, 0.975])
        tail = min((gap <= 0).mean(), (gap >= 0).mean())
        return {"difference": round(float(np.nanmean(table[0]) - np.nanmean(table[1])), 4),
                "low": round(float(low), 4), "high": round(float(high), 4), "p": round(min(1, 2 * float(tail) + 1 / draws), 4),
                "people": [int(side.sum()) for side in present]}


class Experiment:
    def __init__(self):
        self.rows = Gallery.read()

    def halves(self, **settings) -> Halves:
        return Halves(Settings(**settings), self.rows)

    def choose(self):
        table = {}
        for name, window in WINDOWS.items():
            halves = self.halves(after=window)
            book = halves.book(development=True)
            listeners = book.listeners()
            table[name] = {"after": window, "listeners": asdict(listeners), "everyone": asdict(book.change()),
                           "caller_alone": asdict(book.caller()), "phantoms": asdict(book.change(Reading.phantoms)),
                           "strength": round(abs(listeners.value) / ((listeners.high - listeners.low) / 3.92), 3)}
            print(name, "listeners", listeners, "| all birds", book.change(), "| lone caller", book.caller())
        chosen = max(table, key=lambda name: table[name]["strength"])
        save("chosen.json", {"window": chosen, "after": WINDOWS[chosen],
                             "sign": int(np.sign(table[chosen]["listeners"]["value"])), "development": table}, HERE)
        print("chosen:", chosen)

    def score(self):
        chosen = json.loads((HERE / "chosen.json").read_text())
        halves = self.halves(after=tuple(chosen["after"]))
        book = halves.book(development=False)
        primary = book.listeners()
        results = {
            "chosen": {key: chosen[key] for key in ("window", "after", "sign")},
            "funnel": {f"{kind}: {reason}": count for (kind, reason), count in sorted(halves.gallery.lost.items())},
            "held_out": self._report(book),
            "everyone": self._report(halves.book()),
            "verdict": self._verdict(primary, book, chosen["sign"]),
            "secondary": self._secondaries(halves),
            "time_course": self._courses(halves),
        }
        save("results.json", results, HERE)
        print(json.dumps({key: results[key] for key in ("verdict", "held_out", "secondary")}, indent=1))

    @staticmethod
    def _report(book: Reckoning) -> dict:
        return {
            "calls_with_company": len(book.calls), "people": len({event.person for event in book.calls}),
            "listeners": asdict(book.listeners()),
            "listeners_if_the_caller_moves_twice_as_much": asdict(book.listeners(caller_times=2.0)),
            "all_birds": asdict(book.change()),
            "lone_caller": asdict(book.caller()),
            "caller_change_that_would_explain_it": book.tipping_point(),
            "without_the_top_bird": asdict(book.change(Reading.without_top, against=Reading.birds)),
            "without_the_bottom_bird": asdict(book.change(Reading.without_bottom, against=Reading.birds)),
            "phantoms": asdict(book.change(Reading.phantoms)),
            "listeners_beyond_phantoms": asdict(book.listeners(Reading.beyond_phantoms)),
        }

    @staticmethod
    def _verdict(primary, book: Reckoning, sign: int) -> dict:
        tests = {
            "clear of zero in the chosen direction": primary.clear and np.sign(primary.value) == sign,
            "at least a tenth": abs(primary.value) >= SMALLEST,
            "stands if the caller moves twice as much": np.sign(book.listeners(caller_times=2.0).value) == np.sign(primary.value),
            "stands beyond the phantoms": book.listeners(Reading.beyond_phantoms).clear,
            "a lone caller is seen to move": book.caller().low > 0,
        }
        tests = {name: bool(value) for name, value in tests.items()}
        if all(tests.values()):
            word = "holds"
        elif primary.clear:
            word = "mixed"
        else:
            word = "null" if max(abs(primary.low), abs(primary.high)) <= TOO_WIDE else "underpowered"
        return {"word": word, "tests": tests, "primary": asdict(primary)}

    def _secondaries(self, halves: Halves) -> dict:
        calls = [event for event in halves.calls if event.birds >= 2 and event.person not in halves.development]
        alarm = lambda event: event.heard["type_around"]["alarm call"] >= 0.5
        return {
            "alarm_like_minus_other": Difference(calls, Reading.birds, alarm).estimate(),
            "posture_call_minus_quiet": self._posture(halves, calls),
            "loud_minus_faint": Difference(calls, Reading.birds, self._louder(calls)).estimate(),
        }

    @staticmethod
    def _louder(calls):
        middle = float(np.median([event.call["rise_db"] for event in calls]))
        return lambda event: event.call["rise_db"] >= middle

    @staticmethod
    def _posture(halves: Halves, calls: list[Event]) -> dict:
        called, quiet = load("posture-call.json"), load("posture-quiet.json")
        resting = [event for event in halves.quiet if event.birds >= 2]
        known = {**called, **quiet}

        def taller(event):
            values = [value for value in known[event.id] if value is not None]
            return float(np.mean(values)) if len(values) >= 2 else np.nan

        resting = [replace(event, person=f"quiet {event.person}") for event in resting]
        return Difference(calls + resting, taller, lambda event: event.kind == "call").estimate()

    def _courses(self, halves: Halves) -> dict:
        course = TimeCourse(halves, self.rows)
        held = [event for event in halves.calls if event.person not in halves.development]
        quiet = {1: [e for e in halves.quiet if e.birds == 1], 2: [e for e in halves.quiet if e.birds >= 2]}
        flocks, loners = [e for e in held if e.birds >= 2], [e for e in held if e.birds == 1]
        lines = {"birds in company": course.of(flocks) - course.of(quiet[2]),
                 "phantoms beside them": course.of(flocks, "phantoms") - course.of(quiet[2], "phantoms"),
                 "lone callers": course.of(loners) - course.of(quiet[1])}
        return {"starts_s": BINS.tolist(), **{name: np.round(line, 3).tolist() for name, line in lines.items()}}


if __name__ == "__main__":
    getattr(Experiment(), {"choose": "choose", "score": "score"}[sys.argv[1]])()
