"""The comparison PLAN.md declares: calls before and after a verified event,
against the same seconds around matched moments when nobody arrived.

    pipelines/representation/.venv-birdnet/bin/python experiments/0323-someone-arrives/compare.py power
    pipelines/representation/.venv-birdnet/bin/python experiments/0323-someone-arrives/compare.py score
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property

import numpy as np
from scipy.stats import wilcoxon

from calls import GUARD_S, count
from moments import HERE, OUT_DIR

SEED = 323
ROUNDS, RESAMPLES = 5000, 4000
MATCHES = 20
PERSON = 0.25
FEWEST_TO_SWAP = 5
MEASURES = {"duration_ms": "fwhm_s", "pitch_hz": "f0", "harmonic_share": "harmonic", "level_db": "db"}
APPROACH_S = 3.0


class Listened:
    """One moment and the calls around it."""

    def __init__(self, row: dict):
        self.row = row
        self.key, self.uploader, self.reach = row["key"], row["uploader"], row["reach"]
        self.before, self.after = count(row["calls"], self.reach)

    @property
    def total(self) -> int:
        return self.before + self.after

    @property
    def shift(self) -> float:
        """-1 when every call came before, +1 when every call came after."""
        return (self.after - self.before) / self.total

    @cached_property
    def person(self) -> float:
        return max(w["person"] for w in self.row["windows"])

    def side(self, name: str, after: bool) -> np.ndarray:
        calls = [c for c in self.row["calls"] if (GUARD_S <= c["onset"] if after else c["offset"] <= -GUARD_S)]
        return np.array([c[name] for c in calls], dtype=float)

    def change(self, name: str) -> float | None:
        if not self.before or not self.after:
            return None
        return float(np.median(self.side(name, True)) - np.median(self.side(name, False)))

    @property
    def floor_rise(self) -> float:
        return self.row["floors_db"][1] - self.row["floors_db"][0]

    @property
    def approach(self) -> float | None:
        """Calls a second in the last seconds before the moment, against the
        seconds before those, on the same scale as `shift`."""
        onsets = np.array([c["onset"] for c in self.row["calls"] if c["offset"] <= -GUARD_S])
        if not len(onsets):
            return None
        late = (onsets >= -APPROACH_S).sum() / (APPROACH_S - GUARD_S)
        early = (onsets < -APPROACH_S).sum() / (self.reach - APPROACH_S)
        return float((late - early) / (late + early))

    @property
    def place(self) -> np.ndarray:
        """What a control has to resemble, in units of a fair-sized difference."""
        return np.array([np.log2(self.total), np.log2(max(self.row["before"], 1)), self.row["t"] / self.row["seconds"] / 0.25,
                         np.log2(self.row["seconds"]) / 1.5, self.reach / 1.5])


class Controls:
    def __init__(self, rows: list[Listened], matches: int = MATCHES):
        self.rows, self.matches = rows, matches
        self.places = np.array([row.place for row in rows])

    @classmethod
    def load(cls, name: str = "controls.json", spoiled: set | None = None) -> "Controls":
        """Control moments, one copy of each recording, without any strip on
        which something was seen to arrive."""
        twins = json.loads((OUT_DIR / "duplicates.json").read_text())
        spoiled = spoiled or set()
        rows = [Listened({**row, "uploader": twins["person"].get(row["uploader"], row["uploader"])})
                for row in json.loads((OUT_DIR / name).read_text())
                if row["key"] not in twins["dropped"] and (row["key"], row["t"]) not in spoiled]
        return cls([row for row in rows if row.total >= 2])

    def keep(self, test) -> "Controls":
        return Controls([row for row in self.rows if test(row)], self.matches)

    def like(self, event: Listened, read) -> list[float]:
        """What `read` gives at the nearest moments in other people's clips,
        at most two from any one person."""
        order = np.linalg.norm(self.places - event.place, axis=1).argsort()
        taken, values = defaultdict(int), []
        for at in order:
            row = self.rows[at]
            if row.uploader == event.uploader or taken[row.uploader] >= 2:
                continue
            value = read(row)
            if value is not None:
                taken[row.uploader] += 1
                values.append(value)
            if len(values) == self.matches:
                break
        return values

    def same_clip(self, event: Listened, read) -> list[float]:
        return [value for row in self.rows if row.key == event.key and (value := read(row)) is not None]


@dataclass
class Pair:
    person: str
    event: float
    matched: np.ndarray


class Contrast:
    """Events less their matched controls, averaged inside a person, then
    over people."""

    def __init__(self, pairs: list[Pair], seed: int = SEED):
        self.pairs = pairs
        self.draw = np.random.default_rng(seed)
        self.people = sorted({pair.person for pair in pairs})

    @classmethod
    def of(cls, events: list[Listened], controls: Controls, read, same_clip: bool = False) -> "Contrast":
        find = controls.same_clip if same_clip else controls.like
        pairs = [Pair(e.uploader, value, np.array(matched)) for e in events
                 if (value := read(e)) is not None and len(matched := find(e, read))]
        return cls(pairs)

    def per_person(self, value) -> np.ndarray:
        by = defaultdict(list)
        for pair in self.pairs:
            by[pair.person].append(value(pair))
        return np.array([np.mean(by[person]) for person in self.people])

    def _null(self, difference: np.ndarray) -> tuple[np.ndarray, str]:
        """Swaps each event for one of its own matched moments. With only one
        or two to swap for that can hardly move, so signs are flipped instead."""
        if min(len(pair.matched) for pair in self.pairs) >= FEWEST_TO_SWAP:
            return np.array([self.per_person(lambda p: self.draw.choice(p.matched) - p.matched.mean()).mean()
                             for _ in range(ROUNDS)]), "swap"
        signs = self.draw.choice([-1, 1], (ROUNDS, len(difference)))
        return (signs * difference).mean(axis=1), "sign flip"

    def result(self) -> dict:
        people = len(self.people)
        out = {"events": len(self.pairs), "people": people}
        if people < 6:
            return out | {"event_mean": float(np.mean([p.event for p in self.pairs])) if self.pairs else None, "p": None}
        difference = self.per_person(lambda p: p.event - p.matched.mean())
        estimate = float(difference.mean())
        null, how = self._null(difference)
        boots = np.array([self.draw.choice(difference, people).mean() for _ in range(RESAMPLES)])
        return out | {"event_mean": float(self.per_person(lambda p: p.event).mean()),
                      "matched_mean": float(self.per_person(lambda p: p.matched.mean()).mean()),
                      "difference": estimate, "median_difference": float(np.median(difference)),
                      "without_three_furthest": float(np.sort(np.sign(estimate) * difference)[:-3].mean() * np.sign(estimate)),
                      "interval": [float(np.quantile(boots, 0.025)), float(np.quantile(boots, 0.975))],
                      "p": float((1 + (np.abs(null) >= abs(estimate)).sum()) / (1 + ROUNDS)),
                      "p_from": how, "p_signed_rank": float(wilcoxon(difference).pvalue) if np.any(difference) else 1.0,
                      "people_above_zero": float((difference > 0).mean())}


def shift(row: Listened) -> float | None:
    return row.shift if row.total >= 2 else None


def holm(results: dict[str, dict]):
    ranked = sorted((name for name in results if results[name].get("p") is not None), key=lambda name: results[name]["p"])
    worst = 0.0
    for place, name in enumerate(ranked):
        worst = max(worst, min(1.0, results[name]["p"] * (len(ranked) - place)))
        results[name]["p_holm"] = worst


class Power:
    """How big a change the design would see, from control moments alone."""

    def __init__(self, controls: Controls):
        self.controls = controls

    def table(self) -> dict:
        draw = np.random.default_rng(SEED)
        values = defaultdict(list)
        for row in self.controls.rows:
            values[row.uploader].append(row.shift)
        people = np.array([np.mean(v) for v in values.values()])
        spread = float(np.std(people, ddof=1))
        out = {"control_moments": len(self.controls.rows), "control_people": len(people), "mean_shift": float(people.mean()),
               "standard_error": spread / len(people) ** 0.5, "spread_between_people": spread}
        for number in (30, 40, 60, 80, 100):
            error = spread * (1 / number + 1 / len(people)) ** 0.5
            out[f"seen_8_times_in_10_with_{number}"] = round(2.8 * error, 3)
        draw.shuffle(people)
        return out


if __name__ == "__main__":
    if sys.argv[1] == "power":
        print(json.dumps(Power(Controls.load()).table(), indent=1))
    else:
        from report import Report

        results = Report().all()
        (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
        print(json.dumps(results, indent=1))
