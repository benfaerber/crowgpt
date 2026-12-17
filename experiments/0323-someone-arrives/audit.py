"""The audit's own scoring of 0323. Shares no code with compare.py, report.py
or marks.py: it reads the frozen marks, the stored calls and the second
reading, and writes audit.json.

    pipelines/representation/.venv-birdnet/bin/python experiments/0323-someone-arrives/audit.py
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "experiments" / HERE.name
GUARD_S, NEAREST, PER_PERSON = 0.5, 20, 2
SWAPS, RESAMPLES, TRIALS, DRAWS = 5000, 4000, 300, 20000
COUNTER_FINDS = 0.72


def shift_of(before: int, after: int) -> float:
    return (after - before) / (after + before) if after + before else 0.0


class Moment:
    def __init__(self, row: dict, calls: list[dict] | None = None):
        self.row, self.uploader, self.person, self.reach = row, row["uploader"], row["uploader"], row["reach"]
        self.calls = row["calls"] if calls is None else calls
        self.early = [c for c in self.calls if c["onset"] >= -self.reach and c["offset"] <= -GUARD_S]
        self.late = [c for c in self.calls if c["onset"] >= GUARD_S and c["offset"] <= self.reach]
        self.counts = len(self.early), len(self.late)

    @property
    def name(self) -> tuple[str, float]:
        return self.row["key"], self.row["t"]

    @property
    def voice(self) -> float:
        return max(w["person"] for w in self.row["windows"])

    def place(self) -> np.ndarray:
        row = self.row
        return np.array([np.log2(sum(self.counts)), np.log2(max(row["before"], 1)), 4 * row["t"] / row["seconds"],
                         np.log2(row["seconds"]) / 1.5, self.reach / 1.5])

    def shift(self) -> float:
        return shift_of(*self.counts)

    def level(self) -> float | None:
        if not all(self.counts):
            return None
        return float(np.median([c["db"] for c in self.late]) - np.median([c["db"] for c in self.early]))

    def between(self, early: tuple[float, float], late: tuple[float, float]) -> float | None:
        if max(-early[0], late[1]) > self.reach:
            return None
        rates = [sum(a <= c["onset"] and c["offset"] <= b for c in self.calls) / (b - a) for a, b in (early, late)]
        return (rates[1] - rates[0]) / sum(rates) if sum(rates) else None

    def with_counts(self, before: int, after: int, person: str) -> "Moment":
        twin = object.__new__(Moment)
        twin.__dict__.update(self.__dict__ | {"counts": (before, after), "person": person})
        return twin


class Matched:
    """Each event less the mean of its nearest quiet moments, one person one vote."""

    def __init__(self, quiet: list[Moment], read=Moment.shift, seed: int = 1):
        self.quiet = [(m, v) for m in quiet if (v := read(m)) is not None]
        self.places = np.array([m.place() for m, _ in self.quiet])
        self.read, self.draw = read, np.random.default_rng(seed)

    def nearest(self, event: Moment) -> np.ndarray:
        taken, values = Counter(), []
        for at in np.linalg.norm(self.places - event.place(), axis=1).argsort(kind="stable"):
            moment, value = self.quiet[at]
            if moment.uploader != event.uploader and taken[moment.uploader] < PER_PERSON:
                taken[moment.uploader] += 1
                values.append(value)
                if len(values) == NEAREST:
                    break
        return np.array(values)

    def score(self, events: list[Moment], swaps: int = SWAPS, resamples: int = RESAMPLES) -> dict:
        events = [e for e in events if self.read(e) is not None]
        near = np.array([self.nearest(e) for e in events])
        value = np.array([self.read(e) for e in events])
        people = sorted({e.person for e in events})
        votes = np.array([[e.person == p for e in events] for p in people], dtype=float)
        votes /= votes.sum(axis=1, keepdims=True)
        middle = near.mean(axis=1)
        gap = votes @ (value - middle)
        picks = near[np.arange(len(events))[:, None], self.draw.integers(0, NEAREST, (len(events), swaps))]
        null = votes.mean(axis=0) @ (picks - middle[:, None])
        boots = gap[self.draw.integers(0, len(gap), (resamples, len(gap)))].mean(axis=1)
        return {"events": len(events), "people": len(people), "arrivals": float((votes @ value).mean()),
                "quiet": float((votes @ middle).mean()), "difference": float(gap.mean()),
                "interval": [float(q) for q in np.quantile(boots, [0.025, 0.975])],
                "p": float((1 + (np.abs(null) >= abs(gap.mean())).sum()) / (1 + swaps))}


class Evidence:
    def __init__(self):
        self.twins = json.loads((DATA / "duplicates.json").read_text())
        self.labels = json.loads((HERE / "labels.json").read_text())["arrivals"]
        self.second = {r[0]: r[1:] for r in map(str.split, (HERE / "audit-marks.txt").read_text().splitlines())}
        self.recounted = {(k, t): c for k, t, c in json.loads((DATA / "audit" / "recount.json").read_text())}
        self.gate = None

    def _moment(self, row: dict) -> Moment:
        calls = None if self.gate is None else self.recounted[(row["key"], row["t"])][self.gate]
        return Moment(row, calls)

    def arrivals(self, name: str = "events-heard.json") -> list[Moment]:
        rows = [self._moment(r) for r in json.loads((DATA / name).read_text()) if r["kind"] == "arrival"]
        return [m for m in rows if sum(m.counts) >= 2]

    def quiet(self) -> list[Moment]:
        rows = [self._moment(r | {"uploader": self.twins["person"].get(r["uploader"], r["uploader"])})
                for r in json.loads((DATA / "controls.json").read_text()) if r["key"] not in self.twins["dropped"]]
        return [m for m in rows if sum(m.counts) >= 2]

    def accepted(self, sheet: str) -> bool:
        return self.second[sheet][0] == "y"

    def beside_raptor(self, sheet: str) -> bool:
        return self.second[sheet][-1] == "raptor"

    def agreement(self) -> dict:
        def first(row: dict) -> bool:
            mark = row["mark"]
            return mark["answer"] == "y" and mark["t"] is not None and mark["newcomer"] != "other" and (mark["before"] or 0) >= 1
        table = Counter((row["kind"], first(row), self.accepted(row["sheet"])) for row in self.labels)
        one, two = (np.array(x) for x in zip(*((first(r), self.accepted(r["sheet"])) for r in self.labels)))
        chance = one.mean() * two.mean() + (1 - one.mean()) * (1 - two.mean())
        apart = [abs(r["mark"]["t"] - float(self.second[r["sheet"]][1])) for r in self.labels if first(r) and self.accepted(r["sheet"])]
        only = [(r["sheet"], r["mark"]["answer"], self.second[r["sheet"]][-1]) for r in self.labels
                if self.accepted(r["sheet"]) and not first(r)]
        return {"strips": len(one), "first_verified": int(one.sum()), "both": table["arrival", True, True],
                "first_only": table["arrival", True, False], "second_only": len(only),
                "second_only_beside_a_raptor": sum(x[2].startswith("raptor") for x in only),
                "decoys_marked_by_second": table["pretend", False, True], "same_answer": float((one == two).mean()),
                "kappa": float(((one == two).mean() - chance) / (1 - chance)),
                "times_within_0.45_s": sum(gap <= 0.45 for gap in apart), "largest_time_gap_s": round(max(apart), 2)}


class StandIns:
    """Quiet moments put in the place of the real arrivals, so the true answer
    is nothing, or exactly what is injected."""

    def __init__(self, arrivals: list[Moment], quiet: list[Moment], read=Moment.shift, seed: int = 5):
        self.test, self.draw = Matched(quiet, read, seed), np.random.default_rng(seed)
        self.arrivals = [a for a in arrivals if read(a) is not None]
        self.near = [np.linalg.norm(self.test.places - a.place(), axis=1).argsort()[:NEAREST] for a in self.arrivals]

    def set(self, inject=None) -> list[Moment]:
        out = []
        for arrival, near in zip(self.arrivals, self.near):
            quiet = self.test.quiet[near[self.draw.integers(NEAREST)]][0]
            counts = quiet.counts if inject is None else inject(*quiet.counts)
            if sum(counts) >= 2:
                out.append(quiet.with_counts(*counts, arrival.person))
        return out

    def trials(self, inject=None) -> dict:
        results = [self.test.score(self.set(inject), swaps=1000, resamples=400) for _ in range(TRIALS)]
        passed = [r["p"] < 0.05 and abs(r["difference"]) >= 0.1 and np.prod(r["interval"]) > 0 for r in results]
        return {"mean_difference": float(np.mean([r["difference"] for r in results])),
                "spread": float(np.std([r["difference"] for r in results])),
                "p_below_0.05": float(np.mean([r["p"] < 0.05 for r in results])), "passes_bar": float(np.mean(passed))}

    def calibrated(self, observed: float) -> dict:
        gap = [value - self.test.nearest(m).mean() for m, value in self.test.quiet]
        people = sorted({a.person for a in self.arrivals})
        votes = np.array([[a.person == p for a in self.arrivals] for p in people], dtype=float)
        weight = (votes / votes.sum(axis=1, keepdims=True)).mean(axis=0)
        picks = np.array(self.near)[np.arange(len(weight))[:, None], self.draw.integers(0, NEAREST, (len(weight), DRAWS))]
        fake = weight @ np.array(gap)[picks]
        return {"fake_mean": float(fake.mean()), "fake_spread": float(fake.std()),
                "p": float((np.abs(fake - fake.mean()) >= abs(observed - fake.mean())).mean())}

    def power(self) -> dict:
        usual = float(np.mean([m.counts[1] for m, _ in self.test.quiet]))

        def fewer(keep):
            return lambda before, after: (before, int(self.draw.binomial(after, keep)))

        def more(fold, finds):
            def inject(before, after):
                added = self.draw.poisson((fold - 1) * usual)
                return before, int(self.draw.binomial(after + added, finds)) if added else after
            return inject
        return {"nothing": self.trials()} | {
            f"calls after cut to {keep:.0%}": self.trials(fewer(keep)) for keep in (0.75, 0.6, 0.5, 0.4)} | {
            f"calls after times {fold}, {name}": self.trials(more(fold, finds)) for fold in (1.5, 2, 2.5, 3)
            for name, finds in (("perfect counter", 1.0), ("counter finding 72% of a mixture", COUNTER_FINDS))}


class BlindCount:
    """Calls counted by eye on 28 unmarked spectrograms with the moment hidden."""

    def __init__(self, evidence: Evidence):
        self.key = json.loads((DATA / "audit" / "blind_key.json").read_text())
        self.onsets = {r[0]: np.array(r[1:], float) for r in map(str.split, (HERE / "audit-onsets.txt").read_text().splitlines())}
        self.recounted = evidence.recounted

    def table(self) -> dict:
        eye = {}
        for row in self.key:
            at = self.onsets[row["n"]] - row["offset"]
            eye[row["n"]] = int(((at >= -9) & (at <= -0.8)).sum()), int(((at >= 0.5) & (at <= 8.7)).sum())
        out = {"excerpts": len(eye), "calls_by_eye": sum(map(sum, eye.values()))}
        for gate in ("as planned", "loose", "none"):
            found = {r["n"]: Moment({"uploader": "", "reach": 9.0}, self.recounted[(r["key"], r["t"])][gate]).counts for r in self.key}
            pairs = np.array([(shift_of(*eye[n]), shift_of(*found[n])) for n in eye if sum(eye[n])])
            out[gate] = {"calls": sum(map(sum, found.values())), "correlation": float(np.corrcoef(pairs.T)[0, 1]),
                         "one_sided_but_not_by_eye": sum(min(found[n]) == 0 < min(eye[n]) for n in eye),
                         "one_sided": sum(min(found[n]) == 0 for n in eye)}
        return out


class Audit:
    def __init__(self):
        self.evidence = Evidence()
        self.arrivals, self.quiet = self.evidence.arrivals(), self.evidence.quiet()

    def subsets(self) -> dict:
        sheet, test = (lambda m: m.row["sheet"]), Matched(self.quiet)
        both = [m for m in self.arrivals if self.evidence.accepted(sheet(m))]
        extra = self.evidence.arrivals("audit/extra.json")
        replaced = {sheet(m) for m in extra}
        wide = [m for m in both if sheet(m) not in replaced] + extra
        busy = {r["key"] for r in json.loads((DATA / "gate.json").read_text()) if r["kind"] == "arrival"}
        reposts = {k for pair in json.loads((DATA / "audit" / "reposts.json").read_text())
                   if pair["peak"] > 0.5 for k in (min(m[0] for m in pair["moments"]),)}
        return {"as the author scored it": test.score(self.arrivals),
                "both readers accept": test.score(both),
                "both readers accept, times alike": test.score([m for m in both if sheet(m) not in replaced]),
                "both accept, no raptor being joined": test.score([m for m in both if not self.evidence.beside_raptor(sheet(m))]),
                "every arrival the second reader accepts": test.score(wide),
                "those, no raptor being joined": test.score([m for m in wide if not self.evidence.second[sheet(m)][-1].startswith("raptor")]),
                "a missed repost left out": Matched([m for m in self.quiet if m.row["key"] not in reposts]).score(self.arrivals),
                "quiet moments from clips with a candidate arrival": Matched([m for m in self.quiet if m.row["key"] in busy]).score(self.arrivals),
                "quiet moments from other clips": Matched([m for m in self.quiet if m.row["key"] not in busy]).score(self.arrivals),
                "six calls or more": Matched([m for m in self.quiet if sum(m.counts) >= 6]).score(
                    [m for m in self.arrivals if sum(m.counts) >= 6])}

    def windows(self) -> dict:
        spans = {"real moment, 3 s each side": ((-3.5, -0.5), (0.5, 3.5)), "real moment, 5.5 s each side": ((-6, -0.5), (0.5, 6)),
                 "false moment 4.75 s early": ((-9, -5), (-4.5, -0.5)), "false moment 4.75 s late": ((0.5, 4.5), (5, 9))}
        return {name: Matched(self.quiet, lambda m, s=span: m.between(*s)).score(self.arrivals) for name, span in spans.items()}

    def counters(self) -> dict:
        out = {}
        for gate in ("as planned", "loose", "none"):
            self.evidence.gate = gate
            arrivals, quiet = self.evidence.arrivals(), self.evidence.quiet()
            silent = [[m for m in rows if m.voice < 0.25] for rows in (arrivals, quiet)]
            out[gate] = {"all": Matched(quiet).score(arrivals), "no person heard": Matched(silent[1]).score(silent[0]),
                         "one_sided": float(np.mean([min(m.counts) == 0 for m in arrivals])),
                         "level_db": Matched(quiet, Moment.level).score(arrivals)}
        self.evidence.gate = None
        return out

    def level(self) -> dict:
        result = Matched(self.quiet, Moment.level).score(self.arrivals)
        accepted = [m for m in self.arrivals if self.evidence.accepted(m.row["sheet"])]
        return {"all": result, "both readers accept": Matched(self.quiet, Moment.level).score(accepted),
                "same arrivals and quiet moments, other counters": self.level_recounted(),
                "against fake arrivals": StandIns(self.arrivals, self.quiet, Moment.level).calibrated(result["difference"])}

    def level_recounted(self) -> dict:
        measured = {m.name for m in self.arrivals + self.quiet if m.level() is not None}
        out = {}
        for gate in ("as planned", "loose", "none"):
            self.evidence.gate = gate
            arrivals, quiet = ([m for m in rows if m.name in measured] for rows in (self.evidence.arrivals(), self.evidence.quiet()))
            out[gate] = Matched(quiet, Moment.level).score(arrivals)
            out[gate]["calls_per_arrival"] = float(np.mean([sum(m.counts) for m in arrivals]))
        self.evidence.gate = None
        return out

    def all(self) -> dict:
        subsets = self.subsets()
        fake = StandIns(self.arrivals, self.quiet)
        return {"agreement": self.evidence.agreement(), "primary": subsets,
                "against_fake_arrivals": fake.calibrated(subsets["as the author scored it"]["difference"]),
                "power": fake.power(), "windows": self.windows(), "counters": self.counters(),
                "blind_count": BlindCount(self.evidence).table(), "level": self.level(),
                "nearest_audio": json.loads((DATA / "audit" / "reposts.json").read_text())[:4]}


if __name__ == "__main__":
    results = Audit().all()
    results["nearest_audio"] = [{k: row[k] for k in ("peak", "kinds", "one_person")} for row in results["nearest_audio"]]
    (HERE / "audit.json").write_text(json.dumps(results, indent=1) + "\n")
