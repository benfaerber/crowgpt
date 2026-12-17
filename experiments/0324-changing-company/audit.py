"""Independent audit of 0324. Reads only the raw table and shares no code with the analysis."""

import csv
import itertools
import json
import os
import re
from collections import defaultdict
from datetime import date, datetime
from math import exp, log
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data"))
SOURCE = DATA / "experiments" / "0256-independent-sequences" / "sequences.csv"
OUT = DATA / "experiments" / HERE.name
D = date


def pct(x):
    return round(100 * (exp(x) - 1), 1)


def file_day(name, typed):
    if m := re.search(r"(20\d\d)(\d\d)(\d\d)", name):
        y, mo, d = map(int, m.groups())
    elif m := re.search(r"(\d{1,2})\.(\d{1,2})\.(20\d\d)", name):
        d, mo, y = map(int, m.groups())
    elif m := re.search(r"(\d\d)\.(\d\d)\. ", name):
        d, mo, y = int(m[1]), int(m[2]), typed.year
    else:
        return None
    try:
        return D(y, mo, d)
    except ValueError:
        return None


class Marks:
    """Sequences rebuilt from rows, with the exclusions of 0256 written again from its README."""

    def __init__(self):
        with open(SOURCE, encoding="utf8") as f:
            rows = [{k.strip(): v.strip() for k, v in r.items()} for r in csv.DictReader(f)]
        cells = defaultdict(list)
        for r in rows:
            cells[r["filename"], r["individual"], r["sequence_id"]].append(r)
        self.all = [self._build(k, v) for k, v in cells.items()]
        self._own_conflicts()
        self.clean = [s for s in self.all if s["ok"]]
        self.main = [s for s in self.clean if not s["disputed"]]

    @staticmethod
    def _build(key, rows):
        rows = sorted(rows, key=lambda r: float(r["onset"]))
        on = np.array([float(r["onset"]) for r in rows])
        off = np.array([float(r["offset"]) for r in rows])
        width, gap = off - on, on[1:] - off[:-1]
        day = datetime.strptime(rows[0]["date"], "%d.%m.%y").date()
        named = file_day(key[0], day)
        constant = all(
            len({r[f] for r in rows}) == 1
            for f in ("length", "date", "Group", "Groupsize", "Population")
        )
        ok = (
            constant
            and len(rows) == int(rows[0]["length"])
            and all(r["sequence_complete"] == "y" for r in rows)
            and not any(r["comment"] or r["correction"] for r in rows)
            and width.min() > 0.0599999
            and width.max() < 2.0000001
            and (gap >= -1e-6).all()
            and (gap <= 1.000001).all()
        )
        return {
            "file": key[0],
            "bird": key[1],
            "day": day,
            "group": (rows[0]["Group"], int(rows[0]["Groupsize"])),
            "n": int(rows[0]["length"]),
            "on": on,
            "off": off,
            "ok": ok,
            "disputed": named is not None and abs((named - day).days) > 3,
        }

    def _own_conflicts(self):
        by = defaultdict(list)
        for s in self.all:
            by[s["file"], s["bird"]].append(s)
        for group in by.values():
            for a, b in itertools.combinations(sorted(group, key=lambda s: s["on"][0]), 2):
                if b["on"][0] < a["off"][-1]:
                    a["ok"] = b["ok"] = False


class Cage:
    """Daily values of one cage, as birds by dates."""

    def __init__(self, sequences, birds, measure):
        cells = defaultdict(list)
        for s in sequences:
            if s["bird"] in birds:
                cells[s["bird"], s["group"], s["day"]].append(measure(s))
        self.cells = {k: float(np.mean(v)) for k, v in cells.items()}

    def sides(self, before, after, least):
        out = {}
        for bird in sorted({k[0] for k in self.cells}):
            a = [v for k, v in self.cells.items() if k[0] == bird and before(k)]
            b = [v for k, v in self.cells.items() if k[0] == bird and after(k)]
            if min(len(a), len(b)) >= least:
                out[bird] = (a, b)
        return out

    def change(self, before, after, least):
        sides = self.sides(before, after, least)
        return float(np.mean([np.mean(b) - np.mean(a) for a, b in sides.values()])) if sides else np.nan


def window(first, last, groups):
    return lambda k: first <= k[2] <= last and k[1] in groups


BIRDS = {
    "HL": {"alicante", "greeno", "greenz", "white"},
    "HR": {"ibiza", "martinez", "valencia", "xufa"},
    "VL": {"cabezon", "pobla"},
    "VR": {
        "bluepoint", "bluestripes", "redcross", "redpoint",
        "redstripes", "whitecross", "whitepoint", "whitestripes",
    },
    "KG": {"gabi", "hugo", "resa"},
    "BP": {"baerchen", "peter"},
    "FT": {"franz", "toeffel"},
    "RO": {"olaf", "ruediger"},
}
SPANISH = BIRDS["HL"] | BIRDS["HR"] | BIRDS["VL"] | BIRDS["VR"]
STABLE = {"VL": {("VL", 2)}, "VR": {("VR", 7)}, "BP": {("BaerchenPeter", 2)},
          "FT": {("FranzToeffel", 2)}, "RO": {("RuedigerOlaf", 2)}, "HR": {("HR4", 4)}}
# name, moved cage, labels before and after, first day, last day before, last day, sign toward larger, controls
EVENTS = [
    ("HL 4>3", "HL", {("HL", 4)}, {("HL3", 3)}, D(2012, 12, 27), D(2013, 4, 30), D(2013, 9, 30), -1, ("VL", "VR")),
    ("HL 3>2", "HL", {("HL3", 3)}, {("GreenZ&White", 2), ("GreenOWhiteStripes", 2)}, D(2013, 5, 1), D(2013, 9, 30), D(2014, 4, 30), -1, ("HR", "VL")),
    ("HR 2>4", "HR", {("HR", 2)}, {("HR4", 4)}, D(2012, 12, 27), D(2013, 6, 20), D(2014, 4, 30), 1, ("VL", "VR")),
    ("KG 4>3", "KG", {("HugoKlausGabiResa", 4)}, {("KlausGabiResa", 3)}, D(2010, 4, 1), D(2010, 12, 31), D(2012, 9, 30), -1, ("BP", "FT", "RO")),
]
SIGN = np.array([e[7] for e in EVENTS])


def relative(changes):
    """Each cage less the mean of the others, skipping cages with no data."""
    c = np.array([x for x in changes if np.isfinite(x)])
    return np.array([c[i] - np.delete(c, i).mean() for i in range(len(c))])


def changes(cages, least=3, drop=()):
    out = []
    for name, moved, g0, g1, first, cut, last, _, controls in EVENTS:
        next_day = date.fromordinal(cut.toordinal() + 1)
        row = [cages[moved].change(window(first, cut, g0), window(next_day, last, g1), least)]
        for c in controls:
            if c not in drop:
                row.append(cages[c].change(window(first, cut, STABLE[c]), window(next_day, last, STABLE[c]), least))
        out.append(row)
    return out


def score(rows, sign=SIGN):
    """Planned statistic and its signed version, each against every choice of moved cage."""
    rel = [relative(r) for r in rows]
    grid = list(itertools.product(*rel))
    size, signed = np.abs(grid).mean(1), (np.array(grid) * sign).mean(1)
    return {
        "abs": float(size[0]),
        "p_abs": float(np.mean(size >= size[0] - 1e-12)),
        "signed": float(signed[0]),
        "p_signed": float(np.mean(abs(signed) >= abs(signed[0]) - 1e-12)),
        "n": len(grid),
        "relative": [r.tolist() for r in rel],
    }


MEASURES = {
    "count": lambda s: log(s["n"]),
    "duration": lambda s: float(np.mean(np.log(s["off"] - s["on"]))),
}


class Rolled:
    """Null worlds: each cage's daily values slide along its own dates, so noise and drift survive but company does not."""

    def __init__(self, sequences, measure, seed=0):
        self.rng = np.random.default_rng(seed)
        self.table = {}
        for cage, birds in BIRDS.items():
            c = Cage(sequences, birds, measure)
            labels = STABLE.get(cage, set()) | set().union(
                *[e[2] | e[3] for e in EVENTS if e[1] == cage] or [set()]
            )
            cells = {(b, d): v for (b, g, d), v in c.cells.items() if g in labels}
            days = sorted({d for _, d in cells})
            names = sorted({b for b, _ in cells})
            m = np.full((len(names), len(days)), np.nan)
            for (b, d), v in cells.items():
                m[names.index(b), days.index(d)] = v
            self.table[cage] = (days, m)
        self.masks = {}
        for e in EVENTS:
            for cage in (e[1], *e[8]):
                days = self.table[cage][0]
                self.masks[e[0], cage] = (
                    np.array([e[4] <= d <= e[5] for d in days]),
                    np.array([e[5] < d <= e[6] for d in days]),
                )

    @staticmethod
    def _change(m, masks, least):
        out = []
        for row in m:
            a, b = (row[k][np.isfinite(row[k])] for k in masks)
            if min(len(a), len(b)) >= least:
                out.append(b.mean() - a.mean())
        return np.mean(out) if out else np.nan

    def draw(self, least):
        rolled = {}
        for cage, (days, m) in self.table.items():
            rolled[cage] = np.roll(m, self.rng.integers(len(days)), axis=1)
        return [
            [self._change(rolled[c], self.masks[e[0], c], least) for c in (e[1], *e[8])] for e in EVENTS
        ]

    def worlds(self, n, least=3):
        out = []
        while len(out) < n:
            rows = self.draw(least)
            if all(np.isfinite(r[0]) and np.isfinite(r[1:]).sum() >= 1 for r in rows):
                out.append(rows)
        return out


def power(worlds, shift, pattern, rng):
    hits = np.zeros(2)
    for rows in worlds:
        sign = SIGN if pattern == "same direction" else rng.choice([-1, 1], len(EVENTS))
        planted = [[r[0] + shift * s, *r[1:]] for r, s in zip(rows, sign)]
        got = score(planted)
        hits += got["p_abs"] < 0.05, got["p_signed"] < 0.05
    return (hits / len(worlds)).round(3).tolist()


class HalfSplits:
    """Is the early-to-late shift inside one company larger than shuffled dates give?"""

    def __init__(self, sequences, measure, birds=None):
        cells = defaultdict(list)
        for s in sequences:
            cells[s["bird"], s["group"], s["day"]].append(measure(s))
        runs = defaultdict(list)
        for (b, g, d), v in sorted(cells.items(), key=lambda kv: kv[0][2]):
            runs[b, g].append(np.mean(v))
        self.runs = {k: np.array(v) for k, v in runs.items() if len(v) >= 6 and (birds is None or k[0] in birds)}

    @staticmethod
    def _shift(v):
        h = len(v) // 2
        return abs(v[h:].mean() - v[:h].mean())

    def result(self, draws=5000, seed=0):
        rng = np.random.default_rng(seed)
        seen = np.mean([self._shift(v) for v in self.runs.values()])
        null = np.array([np.mean([self._shift(rng.permutation(v)) for v in self.runs.values()]) for _ in range(draws)])
        return {
            "runs": len(self.runs),
            "observed": float(seen),
            "shuffled_mean": float(null.mean()),
            "shuffled_95": float(np.quantile(null, 0.95)),
            "p": float((1 + (null >= seen).sum()) / (1 + draws)),
        }


def across_noise(sequences, measure, draws=5000, seed=0):
    """The shift across each regrouping, against the same dates shuffled between the two sides."""
    rng = np.random.default_rng(seed)
    pairs = []
    for e in EVENTS:
        c = Cage(sequences, BIRDS[e[1]], measure)
        pairs += c.sides(window(e[4], e[5], e[2]), window(date.fromordinal(e[5].toordinal() + 1), e[6], e[3]), 3).values()
    seen = np.mean([abs(np.mean(b) - np.mean(a)) for a, b in pairs])
    null = []
    for _ in range(draws):
        shifts = []
        for a, b in pairs:
            v = rng.permutation(np.r_[a, b])
            shifts.append(abs(v[len(a):].mean() - v[: len(a)].mean()))
        null.append(np.mean(shifts))
    return {"observed": float(seen), "shuffled_mean": float(np.mean(null)), "p": float(np.mean(np.array(null) >= seen))}


def duplicates(sequences):
    """The same run of call lengths and gaps appearing twice."""
    seen = defaultdict(list)
    for s in sequences:
        if s["n"] >= 2:
            shape = np.round(np.r_[s["off"] - s["on"], np.diff(s["on"])], 4)
            seen[tuple(shape)].append(s)
    exact = [v for v in seen.values() if len(v) > 1]
    calls = defaultdict(list)
    for s in sequences:
        for a, b in zip(s["on"], s["off"]):
            calls[round(a, 5), round(b, 5)].append((s["file"], s["bird"]))
    return {
        "sequence_shapes_repeated": len(exact),
        "examples": [[(s["file"], s["bird"], str(s["day"]), s["n"]) for s in v] for v in exact[:6]],
        "identical_onset_offset": len([v for v in calls.values() if len(v) > 1]),
    }


def cages_for(sequences, measure):
    return {k: Cage(sequences, b, measure) for k, b in BIRDS.items()}


def feeding(sequences):
    """Where recordings sit relative to feeding, by the tag at the end of a Spanish file name."""
    out = {}
    for e in EVENTS[:3]:
        for side, lo, hi, g in (("before", e[4], e[5], e[2]), ("after", date.fromordinal(e[5].toordinal() + 1), e[6], e[3])):
            tags = defaultdict(set)
            for s in sequences:
                if s["bird"] in BIRDS[e[1]] and s["group"] in g and lo <= s["day"] <= hi:
                    m = re.search(r"\d([a-z]+)\d?$", s["file"])
                    tags[m[1] if m else "none"].add(s["file"])
            out[f"{e[0]} {side}"] = {k: len(v) for k, v in sorted(tags.items(), key=lambda kv: -len(kv[1]))}
    return out


class Sessions:
    """Planned disturbances (a plastic crow, a person, a trial) beside ordinary recordings of the same bird."""

    PLAIN = re.compile(r"\d(bf|af|pf|am|pm|am:bf|am:af)?\d?$")

    def __init__(self, sequences, measure):
        self.spain = [s for s in sequences if s["bird"] in BIRDS["HL"] | BIRDS["HR"]]
        self.measure = measure

    def plain(self, s):
        return bool(self.PLAIN.search(s["file"]))

    def share(self):
        out = {}
        for e in EVENTS[:3]:
            for side, lo, hi, g in sides_of(e):
                files = {s["file"]: self.plain(s) for s in self.spain if s["bird"] in BIRDS[e[1]] and s["group"] in g and lo <= s["day"] <= hi}
                out[f"{e[0]} {side}"] = f"{sum(not v for v in files.values())} of {len(files)} files were not plain sessions"
        return out

    def effect(self):
        """Test session less plain session, inside one bird and one company."""
        cells = defaultdict(lambda: defaultdict(list))
        for s in self.spain:
            cells[s["bird"], s["group"]][self.plain(s), s["day"]].append(self.measure(s))
        out = {}
        for key, days in sorted(cells.items()):
            a, b = ([np.mean(v) for (q, _), v in days.items() if q == kind] for kind in (True, False))
            if min(len(a), len(b)) >= 3:
                out[f"{key[0]} {key[1][0]}"] = round(float(np.mean(b) - np.mean(a)), 3)
        return out


class Hidden:
    """Marks that coincide with another bird's, and what losing them would do to sequence length."""

    def __init__(self, sequences, seed=0):
        self.rng = np.random.default_rng(seed)
        self.files = defaultdict(lambda: defaultdict(list))
        for s in sequences:
            self.files[s["file"]][s["bird"]].append(s)

    @staticmethod
    def _covered(on, off, others):
        a, b = others
        return np.array([bool(((a < y) & (b > x)).any()) for x, y in zip(on, off)], bool)

    @staticmethod
    def _split(on, off):
        if not len(on):
            return []
        cuts = np.flatnonzero(on[1:] - off[:-1] > 1.0) + 1
        return [len(x) for x in np.split(on, cuts)]

    def side(self, birds, groups, lo, hi, draws=20):
        seen = total = 0
        chance, lost = [], []
        for birds_in in self.files.values():
            span = max(s["off"][-1] for v in birds_in.values() for s in v) + 1
            for bird, seqs in birds_in.items():
                seqs = [s for s in seqs if s["group"] in groups and lo <= s["day"] <= hi]
                if bird not in birds or not seqs:
                    continue
                on, off = (np.concatenate([s[k] for s in seqs]) for k in ("on", "off"))
                order = np.argsort(on)
                on, off = on[order], off[order]
                rest = [s for b, v in birds_in.items() if b != bird for s in v]
                total += len(on)
                if not rest:
                    chance.append((0, len(on)))
                    continue
                a, b = (np.concatenate([s[k] for s in rest]) for k in ("on", "off"))
                seen += self._covered(on, off, (a, b)).sum()
                whole = np.mean(np.log(self._split(on, off)))
                for _ in range(draws):
                    slide = self.rng.uniform(0, span)
                    c = (a + slide) % span
                    hit = self._covered(on, off, (c, c + b - a))
                    chance.append((hit.sum() / draws, len(on) / draws))
                    left = self._split(on[~hit], off[~hit])
                    if left:
                        lost.append(np.mean(np.log(left)) - whole)
        hit, n = np.sum(chance, axis=0)
        return {
            "calls": total,
            "overlapped_seen": round(seen / total, 4),
            "overlapped_by_chance": round(float(hit / n), 4),
            "length_change_if_all_chance_overlaps_were_lost_log": round(float(np.mean(lost)), 4) if lost else 0.0,
        }

    def result(self):
        return {f"{e[0]} {side}": self.side(BIRDS[e[1]], g, lo, hi) for e in EVENTS for side, lo, hi, g in sides_of(e)}


class Season:
    """January to April in two years, bird by bird."""

    ROWS = [("HL four to pair", "HL", {("HL", 4)}, {("GreenZ&White", 2)}), ("HR pair to four", "HR", {("HR", 2)}, {("HR4", 4)}), ("VL unchanged", "VL", {("VL", 2)}, {("VL", 2)})]

    def __init__(self, sequences, measure, seed=0):
        self.rng = np.random.default_rng(seed)
        self.sequences, self.measure = sequences, measure

    def result(self):
        out = {}
        for name, cage, g0, g1 in self.ROWS:
            c = Cage(self.sequences, BIRDS[cage], self.measure)
            birds = c.sides(window(D(2013, 1, 1), D(2013, 4, 30), g0), window(D(2014, 1, 1), D(2014, 4, 30), g1), 3)
            draws = [np.mean([self.rng.choice(b, len(b)).mean() - self.rng.choice(a, len(a)).mean() for a, b in birds.values()]) for _ in range(4000)]
            out[name] = {
                "birds": {k: {"dates": [len(a), len(b)], "percent": pct(np.mean(b) - np.mean(a))} for k, (a, b) in birds.items()},
                "cage_percent": pct(np.mean([np.mean(b) - np.mean(a) for a, b in birds.values()])),
                "day_bootstrap_95_percent": [pct(q) for q in np.quantile(draws, [0.025, 0.975])],
            }
        return out


def sides_of(e):
    return (("before", e[4], e[5], e[2]), ("after", date.fromordinal(e[5].toordinal() + 1), e[6], e[3]))


def by_bird(cages, least=3):
    out = {}
    for e in EVENTS:
        (_, l0, h0, g0), (_, l1, h1, g1) = sides_of(e)
        for b, (x, y) in cages[e[1]].sides(window(l0, h0, g0), window(l1, h1, g1), least).items():
            out[f"{e[0]} {b}"] = {"dates": [len(x), len(y)], "percent": pct(np.mean(y) - np.mean(x))}
    return out


def by_least(sequences, measure, draws=600):
    """The planned minimum of three dates a side, beside every other minimum from one to seven."""
    cages, out = cages_for(sequences, measure), {}
    for n in range(1, 8):
        rows = changes(cages, n)
        got = score(rows)
        null = [score(w) for w in Rolled(sequences, measure, seed=n).worlds(draws, n)]
        out[n] = {
            "relative_percent": [pct(r[0]) for r in got["relative"]],
            "comparison_cages": [int(np.isfinite(r[1:]).sum()) for r in rows],
            "mean_either_direction_percent": pct(got["abs"]),
            "p": round(got["p_abs"], 3),
            "mean_toward_larger_percent": pct(got["signed"]),
            "p_toward_larger": round(got["p_signed"], 3),
            "share_of_rolled_worlds_as_large": round(float(np.mean([abs(w["signed"]) >= abs(got["signed"]) for w in null])), 3),
        }
    return out


def searched(sequences, measure, draws=1500, seed=11):
    """How often the best of the seven minimums looks this good when every cage's dates have been slid."""
    cages, rolled = cages_for(sequences, measure), Rolled(sequences, measure, seed)
    seen = np.array([score(changes(cages, n))["signed"] for n in range(1, 8)])
    null = []
    while len(null) < draws:
        tables = {c: np.roll(m, rolled.rng.integers(len(days)), axis=1) for c, (days, m) in rolled.table.items()}
        row = []
        for n in range(1, 8):
            rows = [[rolled._change(tables[c], rolled.masks[e[0], c], n) for c in (e[1], *e[8])] for e in EVENTS]
            usable = all(np.isfinite(r[0]) and np.isfinite(r[1:]).any() for r in rows)
            row.append(np.mean([s * relative(r)[0] for s, r in zip(SIGN, rows)]) if usable else np.nan)
        null.append(row)
    null = np.array(null)
    sd = np.nanstd(null, axis=0)
    best = np.nanmax(np.abs(null) / sd, axis=1)
    return {
        "best_of_seven_z": float(np.max(np.abs(seen) / sd)),
        "share_of_rolled_worlds_as_good": float(np.mean(best >= np.max(np.abs(seen) / sd))),
        "worlds_usable_by_minimum": np.isfinite(null).mean(0).round(2).tolist(),
    }


def dominance(sequences, measure, draws=20000, seed=0):
    """Bird averages against dominance, ranked and permuted inside each population."""
    from scipy.stats import rankdata

    with open(SOURCE.with_name("demographics.csv"), encoding="utf8") as f:
        people = {r["name"]: r for r in csv.DictReader(f)}
    days = defaultdict(lambda: defaultdict(list))
    for s in sequences:
        days[s["bird"]][s["group"], s["day"]].append(measure(s))
    strata = defaultdict(list)
    for bird, v in days.items():
        elo, csi = float(people[bird]["elo_rating"]), float(people[bird]["csi"])
        if len(v) >= 3 and (elo or csi):
            strata[people[bird]["population"]].append((np.mean([np.mean(x) for x in v.values()]), elo))
    rng = np.random.default_rng(seed)
    pairs = []
    for rows in strata.values():
        x, y = (rankdata(c) / len(rows) for c in zip(*rows))
        pairs.append((x - x.mean(), y - y.mean()))
    scale = np.sqrt(sum(x @ x for x, _ in pairs) * sum(y @ y for _, y in pairs))
    rho = sum(x @ y for x, y in pairs) / scale
    null = np.array([sum(x @ rng.permutation(y) for x, y in pairs) / scale for _ in range(draws)])
    return {"birds": sum(len(x) for x, _ in pairs), "rho": float(rho), "p": float(np.mean(abs(null) >= abs(rho) - 1e-12))}


def drift_interval(rows, skip=()):
    """Signed interval from spread among unchanged cages, with and without the row that repeats another."""
    from scipy.stats import chi2, t

    ss, df = 0.0, 0
    for i, r in enumerate(rows):
        if i not in skip:
            d = np.array([x for x in r[1:] if np.isfinite(x)])
            ss, df = ss + ((d - d.mean()) ** 2).sum(), df + len(d) - 1
    sd = np.sqrt(ss / df)
    rel = [relative(r) for r in rows]
    centre = np.mean([s * r[0] for s, r in zip(SIGN, rel)])
    half = t.ppf(0.975, df) * sd * np.sqrt(sum(1 + 1 / (len(r) - 1) for r in rel)) / len(rel)
    return {
        "sd": float(sd),
        "df": df,
        "interval_percent": [pct(centre - half), pct(centre + half)],
        "sd_95": [float(sd * np.sqrt(df / chi2.ppf(q, df))) for q in (0.975, 0.025)],
    }


def regroupings_for(change, sd, controls=2):
    from scipy.stats import nct, t

    spread, n = sd * np.sqrt(1 + 1 / controls), 2
    while 1 - nct.cdf(t.ppf(0.975, n - 1), n - 1, log(1 + change) / spread * np.sqrt(n)) < 0.8:
        n += 1
    return n


class Pictures:
    """The marks themselves, drawn for a few recordings from each side of a regrouping."""

    def __init__(self, sequences):
        self.files = defaultdict(list)
        for s in sequences:
            self.files[s["file"]].append(s)

    def busiest(self, e, side):
        _, lo, hi, g = sides_of(e)[side]
        hits = [f for f, v in self.files.items() if any(s["group"] in g and s["bird"] in BIRDS[e[1]] and lo <= s["day"] <= hi and not s["disputed"] for s in v)]
        return sorted(hits, key=lambda f: -len(self.files[f]))[:1]

    def draw(self, path, seconds=90):
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        picks = [(f"{e[0]} {name}", f) for e in EVENTS for i, name in enumerate(("before", "after")) for f in self.busiest(e, i)]
        fig, axes = plt.subplots(len(picks), 1, figsize=(15, 2.1 * len(picks)))
        for ax, (title, f) in zip(axes, picks):
            marks = self.files[f]
            starts = np.sort([s["on"][0] for s in marks])
            t0 = max(starts, key=lambda x: ((starts >= x) & (starts < x + seconds)).sum())
            birds = sorted({s["bird"] for s in marks})
            for s in marks:
                y = birds.index(s["bird"])
                ax.broken_barh(list(zip(s["on"] - t0, s["off"] - s["on"])), (y - 0.3, 0.6), color="tab:blue" if s["ok"] else "tab:red")
                if 0 <= s["on"][0] - t0 < seconds:
                    ax.text(s["on"][0] - t0, y + 0.33, s["n"], fontsize=7)
            ax.set(xlim=(0, seconds), ylim=(-0.6, len(birds) - 0.2), yticks=range(len(birds)), yticklabels=birds)
            ax.set_title(f"{title}: {f}, {marks[0]['day']}", fontsize=9, loc="left")
        fig.tight_layout()
        fig.savefig(path, dpi=70)


def smallest(curve):
    ok = [k for k, v in curve.items() if v >= 0.8]
    return ok[0] if ok else None


def main():
    marks = Marks()
    main_set = marks.main
    out = {"sequences": {"all": len(marks.all), "clean": len(marks.clean), "main": len(main_set)}}

    for name, f in MEASURES.items():
        rows = changes(cages_for(main_set, f))
        out[f"primary_{name}"] = {"changes_percent": [[pct(x) if np.isfinite(x) else None for x in r] for r in rows], **score(rows)}

    rows = changes(cages_for(main_set, MEASURES["count"]))
    among = [np.mean(np.abs(relative(r[1:]))) for r in rows]
    out["unchanged_cages_only"] = {"stated_percent": pct(np.mean([np.mean(np.abs(relative(r)[1:])) for r in rows])), "among_themselves_percent": pct(np.mean(among))}

    count = MEASURES["count"]
    last_2013 = [s for s in main_set if not (s["bird"] in BIRDS["VR"] and s["day"].year >= 2014)]
    variants = {
        "VR cut at end of 2013": score(changes(cages_for(last_2013, count))),
        "VR removed": score(changes(cages_for(main_set, count), drop=("VR",))),
        "VL removed": score(changes(cages_for(main_set, count), drop=("VL",))),
        "mean of raw counts": score(changes(cages_for(main_set, lambda s: float(s["n"])))),
        "share of single calls": score(changes(cages_for(main_set, lambda s: float(s["n"] == 1)))),
        "every file, typed dates": score(changes(cages_for(marks.clean, count))),
        "plain sessions only": score(changes(cages_for([s for s in main_set if s["bird"] not in SPANISH or Sessions.PLAIN.search(s["file"])], count))),
    }
    out["variants"] = {k: v and {q: v[q] for q in ("abs", "p_abs", "signed", "p_signed", "n")} for k, v in variants.items()}

    rng = np.random.default_rng(1)
    worlds = Rolled(main_set, count).worlds(600)
    null = [score(w) for w in worlds]
    spread = np.std([n["signed"] for n in null])
    out["rolled_null"] = {
        "mean_abs": float(np.mean([n["abs"] for n in null])),
        "share_abs_as_large": float(np.mean([n["abs"] >= out["primary_count"]["abs"] for n in null])),
        "signed_sd": float(spread),
        "signed_quantiles": np.quantile([n["signed"] for n in null], [0.025, 0.975]).tolist(),
        "share_signed_as_large": float(np.mean([abs(n["signed"]) >= abs(out["primary_count"]["signed"]) for n in null])),
        "false_alarm_abs_signed": power(worlds, 0, "same direction", rng),
    }
    for pattern in ("same direction", "either direction"):
        curve = {f"{q}%": power(worlds, log(1 + q / 100), pattern, rng) for q in (10, 20, 30, 40, 50, 75, 100, 150)}
        out[f"power {pattern}"] = {
            "planned_then_signed": curve,
            "planned_smallest": smallest({k: v[0] for k, v in curve.items()}),
            "signed_smallest": smallest({k: v[1] for k, v in curve.items()}),
        }
    planted = {}
    for q in (-50, -40, -30, -20, 20, 30, 40, 50, 75, 100):
        s = score([[r[0] + log(1 + q / 100) * e[7], *r[1:]] for r, e in zip(rows, EVENTS)])
        planted[f"{q:+d}% in larger company"] = [round(s["p_abs"], 3), round(s["p_signed"], 3)]
    out["planted_in_real_table"] = planted

    moved = {"greeno", "greenz", "white", "ibiza", "martinez", "gabi"}
    out["half_splits"] = {"moved birds": HalfSplits(main_set, count, moved).result(), "all birds": HalfSplits(main_set, count).result()}
    out["across_against_shuffled_dates"] = across_noise(main_set, count)
    out["duplicates"] = duplicates(marks.all)
    out["recording_tags"] = feeding(main_set)
    out["birds_at_three_dates"] = by_bird(cages_for(main_set, count))
    out["by_least_dates"] = by_least(main_set, count)
    out["best_minimum_corrected"] = searched(main_set, count)
    whole = drift_interval(rows)
    out["signed_interval"] = {"as_published": whole, "without_the_repeated_VL_VR_row": drift_interval(rows, skip=(2,))}
    out["regroupings_for_20_percent"] = [regroupings_for(0.2, s) for s in (whole["sd_95"][0], whole["sd"], whole["sd_95"][1])]
    out["dominance"] = {k: dominance(main_set, f) for k, f in MEASURES.items()}
    sessions = Sessions(main_set, count)
    out["session_type"] = {"share": sessions.share(), "effect_log": sessions.effect()}
    out["hidden_calls"] = Hidden(marks.all).result()
    out["season_matched"] = Season(main_set, count).result()
    OUT.mkdir(parents=True, exist_ok=True)
    (HERE / "audit.json").write_text(json.dumps(out, indent=1) + "\n")
    Pictures(marks.all).draw(OUT / "marks.png")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
