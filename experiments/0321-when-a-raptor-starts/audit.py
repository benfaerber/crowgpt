"""Audit of 0321: scores the cached sounds again without using any of the original scoring code.

    OMP_NUM_THREADS=1 pipelines/representation/.venv-birdnet/bin/python experiments/0321-when-a-raptor-starts/audit.py

Needs the files written by audit_audio.py. Writes audit.json.
"""

import json
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data" / "experiments" / HERE.name
BEFORE, AFTER = 0, 1
FAR = 1e6
ALREADY_CALLING = {13002, 14523, 19310}
MISCOUNTED = {24735, 31170}


def load(name: str):
    return json.loads((DATA / name).read_text())


def percent(x: np.ndarray) -> list[float]:
    return np.percentile(x, [2.5, 97.5]).round(3).tolist()


class Side:
    """Caws and uncovered seconds on one side of an onset."""

    def __init__(self, rows: list, newcomer_rows: list, start: float, end: float, line: float = -np.inf):
        spans = []
        for a, b in sorted((r[0] - 0.1, r[1] + 0.1) for r in newcomer_rows if r[6] >= 0.1):
            if spans and a <= spans[-1][1]:
                spans[-1][1] = max(b, spans[-1][1])
            else:
                spans.append([a, b])
        self.length = end - start
        self.free = self.length - sum(max(0.0, min(b, end) - max(a, start)) for a, b in spans)
        self.caws = [r for r in rows if r[5] >= 0.2 and r[5] > r[6] and start <= r[2] < end and r[3] >= line
                     and not any(a <= r[2] <= b for a, b in spans)]


class Change:
    """Log change in calling rate at one onset."""

    def __init__(self, rows: list, newcomer_rows: list, onset: float, side: float, line: float = -np.inf):
        self.before = Side(rows, newcomer_rows, onset - side, onset, line)
        self.after = Side(rows, newcomer_rows, onset + 1.5, onset + 1.5 + side, line)

    @property
    def counts(self) -> tuple[int, int]:
        return len(self.before.caws), len(self.after.caws)

    @property
    def usable(self) -> bool:
        return self.counts[BEFORE] >= 2 and min(self.before.free, self.after.free) >= self.before.length / 3

    def value(self, after: float | None = None) -> float:
        b, a = self.counts
        a = a if after is None else after
        return float(np.log((a + 0.5) / self.after.free / ((b + 0.5) / self.before.free)))


class Event:
    def __init__(self, raw: dict, change: Change):
        self.who, self.name, self.id, self.side = raw["who"], raw["name"], raw["id"], raw["side"]
        self.american = raw["slug"] == "american-crow"
        self.confidence, self.change, self.d = raw["confidence"], change, change.value()
        self.share = raw["share"][AFTER] - raw["share"][BEFORE]
        level = np.median([r[4] for r in change.before.caws])
        self.match_on = np.array([np.log(change.counts[BEFORE]), np.log(raw["onset"]), self.confidence, level, raw["crowd"][BEFORE]])


class Matching:
    """Three songbird events for every raptor event, and the change between them by person."""

    def __init__(self, raptors: list[Event], songbirds: list[Event]):
        self.raptors, self.songbirds = raptors, songbirds
        a, b = (np.array([e.match_on for e in x]) for x in (raptors, songbirds))
        self.distance = np.nansum(((a[:, None] - b[None]) / np.nanstd(b, 0)) ** 2, axis=2)
        people = np.array([e.who for e in songbirds])
        kind = np.array([e.american for e in songbirds])
        for i, e in enumerate(raptors):
            self.distance[i, (people == e.who) | (kind != e.american)] = FAR
        self.people = people

    def greedy(self, rng: np.random.Generator) -> list[tuple[int, list[int]]]:
        free, sets = np.ones(len(self.songbirds), bool), []
        for i in rng.permutation(len(self.raptors)):
            chosen = []
            for j in np.argsort(np.where(free, self.distance[i], 2 * FAR)):
                if len(chosen) == 3 or not free[j] or self.distance[i, j] >= FAR:
                    break
                if self.people[j] not in self.people[chosen]:
                    chosen.append(j)
            if len(chosen) == 3:
                free[chosen] = False
                sets.append((i, chosen))
        return sets

    def optimal(self) -> list[tuple[int, list[int]]]:
        rows, columns = linear_sum_assignment(np.repeat(self.distance, 3, axis=0))
        return [(i, columns[rows // 3 == i].tolist()) for i in range(len(self.raptors))]

    def by_person(self, sets, read=lambda e: e.d) -> np.ndarray:
        people = {}
        for i, js in sets:
            people.setdefault(self.raptors[i].who, []).append(
                (read(self.raptors[i]), np.mean([read(self.songbirds[j]) for j in js])))
        return np.array([np.mean(v, axis=0) for v in people.values()])

    def p(self, sets, changes: np.ndarray, rng: np.random.Generator, draws: int = 2000) -> tuple[float, float]:
        names, owner = np.unique([self.raptors[i].who for i, _ in sets], return_inverse=True)
        weight = 1 / np.bincount(owner)[owner] / len(names)
        table = np.array([[changes[i]] + [self.songbirds[j].d for j in js] for i, js in sets])
        gap = lambda x: x - (table.sum(1) - x) / 3  # noqa: E731
        estimate = weight @ gap(table[:, 0])
        null = gap(table[np.arange(len(table)), rng.integers(4, size=(draws, len(table)))]) @ weight
        return float(estimate), float((1 + (np.abs(null) >= abs(estimate) - 1e-12).sum()) / (draws + 1))


def gap_report(table: np.ndarray, rng: np.random.Generator) -> dict:
    gap = table[:, 0] - table[:, 1]
    boot = gap[rng.integers(len(gap), size=(10_000, len(gap)))].mean(1)
    return {"people": len(gap), "raptor": round(float(table[:, 0].mean()), 3), "songbird": round(float(table[:, 1].mean()), 3),
            "difference": round(float(gap.mean()), 3), "interval": percent(boot)}


class Audit:
    def __init__(self):
        self.rng = np.random.default_rng(2026)
        answers = json.loads((HERE / "review.json").read_text())["raptor"]
        self.raw = {k: load(f"measured/{k}.json") for k in ("raptor", "placebo")}
        self.raw["raptor"] = [e for e in self.raw["raptor"]
                              if answers[str(e["id"])] == "yes" and (not e["jay"] or "Owl" in e["name"])]
        self.raptors, self.songbirds = (self.events(k) for k in ("raptor", "placebo"))
        self.match = Matching(self.raptors, self.songbirds)
        self.sets = self.match.greedy(np.random.default_rng(0))

    def events(self, kind: str) -> list[Event]:
        pairs = ((e, Change(e["heard"]["wide"], e["heard"]["wide"] + e["heard"]["low"], e["onset"], e["side"]))
                 for e in self.raw[kind])
        return [Event(e, c) for e, c in pairs if c.usable]

    def primary(self) -> dict:
        rng, match = self.rng, self.match
        estimate, p = match.p(self.sets, np.array([e.d for e in self.raptors]), rng, 10_000)
        orders = [np.mean(np.diff(match.by_person(match.greedy(np.random.default_rng(s))), axis=1)) * -1 for s in range(300)]
        rates = np.hstack([match.by_person(self.sets, lambda e, s=s: len(s(e).caws) / s(e).free)
                           for s in (lambda e: e.change.before, lambda e: e.change.after)])
        ratio = lambda m: (m[..., 2] / m[..., 0]) / (m[..., 3] / m[..., 1])  # noqa: E731
        boot = rates[rng.integers(len(rates), size=(10_000, len(rates)))].mean(1)
        shared = {e.who for e in self.raptors}
        apart = Matching(self.raptors, [e for e in self.songbirds if e.who not in shared])
        confidence = match.by_person(self.sets, lambda e: e.confidence).mean(0).round(3).tolist()
        mean = rates.mean(0)
        return {
            "events": len(self.raptors), "difference": estimate, "p": p,
            "same_test_300_matching_orders": {"median": float(np.median(orders)), "range": [min(orders), max(orders)]},
            "best_possible_matching": gap_report(match.by_person(match.optimal()), rng),
            "no_person_on_both_sides": gap_report(apart.by_person(apart.greedy(np.random.default_rng(0))), rng),
            "mean_rate_per_s_before_after": {"raptor": mean[[0, 2]].round(3).tolist(), "songbird": mean[[1, 3]].round(3).tolist()},
            "ratio_of_mean_rates": float(ratio(mean)), "ratio_interval": percent(ratio(boot)),
            "onset_confidence_raptor_songbird": confidence}

    def placebo_time(self) -> dict:
        """First half of before against the second half, when no new bird has been heard yet."""
        def halves(e: Event) -> float:
            times = np.array([r[2] for r in e.change.before.caws])
            middle = self.onset[e.id] - e.side / 2
            return float(np.log(((times >= middle).sum() + 0.5) / ((times < middle).sum() + 0.5)))
        self.onset = {e["id"]: e["onset"] for k in self.raw for e in self.raw[k]}
        return gap_report(self.match.by_person(self.sets, halves), self.rng)

    def power(self, rounds: int = 300) -> dict:
        """Songbird events in the raptor role, with a known share of later caws taken out or added."""
        rng, out = self.rng, {}
        groups = [[i for i, e in enumerate(self.songbirds) if e.american == a] for a in (True, False)]
        whole = Matching(self.songbirds, self.songbirds)
        for factor in (1.0, 0.75, 0.6, 0.55, 0.5, 0.4, 1.25, 1.5, 1.7, 2.0, 2.5):
            shifts, found = [], 0
            for _ in range(rounds):
                chosen = np.concatenate([rng.choice(g, n, replace=False) for g, n in zip(groups, (28, 13))])
                rest = np.setdiff1d(np.arange(len(self.songbirds)), chosen)
                part = object.__new__(Matching)
                part.raptors, part.songbirds = [self.songbirds[i] for i in chosen], [self.songbirds[i] for i in rest]
                part.distance, part.people = whole.distance[np.ix_(chosen, rest)], whole.people[rest]
                after = np.array([e.change.counts[AFTER] for e in part.raptors])
                after = rng.binomial(after, factor) if factor <= 1 else after + rng.poisson(after * (factor - 1))
                changed = np.array([e.change.value(a) for e, a in zip(part.raptors, after)])
                estimate, p = part.p(part.greedy(rng), changed, rng, 1000)
                shifts.append(estimate)
                found += p < 0.05
            out[str(factor)] = {"power": round(found / rounds, 2), "mean_difference": round(float(np.mean(shifts)), 3)}
        return out

    def recount(self) -> dict:
        """The primary again with gates that do not depend on the loud caws before the onset alone."""
        heard = {r["id"]: r for r in load("audit/recount.json")}
        gates = {
            "from before (as published)": lambda f, t: max(f[0] + 8, t[0] - 19),
            "from after": lambda f, t: max(f[1] + 8, t[1] - 19),
            "from both sides": lambda f, t: max(min(f) + 8, max(t) - 19),
            "every sound 8 dB over the quieter side": lambda f, t: min(f) + 8}
        out, kept = {}, {}
        for name, gate in gates.items():
            groups = {}
            for kind in self.raw:
                pairs = []
                for e in self.raw[kind]:
                    h = heard[e["id"]]
                    pairs.append((e, Change(h["rows"], h["rows"], e["onset"], e["side"], gate(h["floor"], h["top"]))))
                groups[kind] = [Event(e, c) for e, c in pairs if c.usable]
            match = Matching(groups["raptor"], groups["placebo"])
            sets = match.greedy(np.random.default_rng(0))
            out[name] = {"events": len(sets), **gap_report(match.by_person(sets), self.rng),
                         "p": round(match.p(sets, np.array([e.d for e in groups["raptor"]]), self.rng, 10_000)[1], 3)}
            kept[name] = {e.id: e for e in groups["raptor"]}
        low = kept["every sound 8 dB over the quieter side"]
        moved = [(e.id, e.change.counts, low[e.id].change.counts) for e in self.raptors
                 if e.id in low and abs(low[e.id].d - e.d) > 1]
        out["raptor events moved by more than 1"] = moved
        return out

    def injected(self) -> dict:
        """Half of the later caws erased from the audio under a raptor the crows never heard."""
        rows = []
        for mix in load("audit/inject.json"):
            pair = [Change(mix[k]["wide"], mix[k]["wide"] + mix[k]["low"], mix["onset"], mix["side"]) for k in ("whole", "halved")]
            if mix["removed"] and all(c.usable for c in pair):
                after = mix["caws_after"]
                known = np.log((after - mix["removed"] + 0.5) / (after + 0.5))
                rows.append((pair[0].value(), pair[1].value(), known))
        table = np.array(rows)
        shift = table[:, 1] - table[:, 0]
        boot = shift[self.rng.integers(len(shift), size=(10_000, len(shift)))].mean(1)
        return {"mixtures": len(table), "known_change": round(float(table[:, 2].mean()), 3),
                "measured_change": round(float(shift.mean()), 3), "interval": percent(boot)}

    def exclusions(self) -> dict:
        """The primary without the events this audit found fault with by eye."""
        out = {}
        for name, bad in (("raptor already calling", ALREADY_CALLING), ("quiet caws missed", MISCOUNTED),
                          ("both", ALREADY_CALLING | MISCOUNTED)):
            match = Matching([e for e in self.raptors if e.id not in bad], self.songbirds)
            out[name] = gap_report(match.by_person(match.greedy(np.random.default_rng(0))), self.rng)
        return out

    def fall(self) -> dict:
        """The fall after an onset in recordings where no new bird arrived."""
        spread = {}

        def mean(name: str, values: dict) -> dict:
            people = np.array([np.mean(v, axis=0) for v in values.values()])
            boot = people[self.rng.integers(len(people), size=(10_000, len(people)))].mean(1)
            spread[name] = boot[:, 0]
            return {"people": len(people), "change": round(float(people[:, 0].mean()), 3), "interval": percent(boot[:, 0]),
                    "mean_rate_after_over_before": round(float(people[:, 2].mean() / people[:, 1].mean()), 3),
                    "rate_interval": percent(boot[:, 2] / boot[:, 1])}

        def row(change: Change) -> tuple[float, float, float]:
            b, a = change.before, change.after
            return change.value(), len(b.caws) / b.free, len(a.caws) / a.free

        out = {}
        for name, kind in (("random", "none"), ("always", "raptor"), ("always", "placebo")):
            people = {}
            for entry in load(f"audit/{name}.json"):
                heard = entry["heard"]
                change = Change(heard["wide"], heard["wide"] + heard["low"], entry["onset"], entry["side"])
                if entry["kind"] == kind and change.usable:
                    people.setdefault(entry["who"], []).append(row(change))
            out[f"{name} {kind}"] = mean(f"{name} {kind}", people)
        for kind, events in (("real raptor", self.raptors), ("real songbird", self.songbirds)):
            people = {}
            for e in events:
                people.setdefault(e.who, []).append(row(e.change))
            out[kind] = mean(kind, people)
        for kind in ("real raptor", "real songbird"):
            out[f"{kind} less random time"] = {"difference": round(out[kind]["change"] - out["random none"]["change"], 3),
                                               "interval": percent(spread[kind] - spread["random none"])}
        return out

    def run(self) -> dict:
        return {name: getattr(self, name)() for name in ("primary", "placebo_time", "power", "recount", "injected", "exclusions", "fall")}


if __name__ == "__main__":
    report = Audit().run()
    (HERE / "audit.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))
