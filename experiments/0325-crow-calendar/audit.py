"""Audit of 0325, scoring side. Written apart from the experiment: it reads the cached tables and imports none of its code.

    nice -n 10 pipelines/representation/.venv-birdnet/bin/python experiments/0325-crow-calendar/audit.py

Run audit_audio.py first for the sound checks; without it they are skipped.
"""

from __future__ import annotations

import hashlib
import json
import pickle
import sqlite3
from collections import defaultdict
from functools import cached_property
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = REPO / "data"
OUT = DATA / "experiments" / HERE.name
NUISANCE = ("snr", "company", "log_seconds", "quiet_tonality", "quiet_centroid")
MACAULAY = ("development", "held_out")


def season_side(row: dict) -> int | None:
    day = row["aligned"]
    return 1 if 46 <= day < 141 else 0 if day >= 305 or day < 46 else None


class Archive:
    """Catalog, window scores and call tables, with the inclusion rules of PLAN.md written out again."""

    def __init__(self):
        self.catalog = json.loads((OUT / "catalog.json").read_text())
        stored = pickle.loads((OUT / "windows.pkl").read_bytes())
        self.scores, self.cut = stored["scores"], stored["begging_cut"]
        self.trained = self._trained({(s, str(r)) for s, r in stored["begging_training"]})
        self.calls = {r["id"]: r for p in sorted((OUT / "parts").glob("*.pkl")) for r in pickle.loads(p.read_bytes())}

    @staticmethod
    def _trained(files: set) -> set[int]:
        db = sqlite3.connect(f"file:{DATA}/corvid.db?mode=ro", uri=True)
        rows = db.execute("SELECT id, source, source_ref FROM recordings WHERE slug = 'american-crow'")
        return {i for i, source, ref in rows if (source, str(ref)) in files}

    def adults(self) -> list[dict]:
        return [row for r in self.catalog if r["id"] not in self.trained and (row := self._adult(r))]

    def _adult(self, r: dict) -> dict | None:
        w, m = self.scores[r["id"]], self.calls[r["id"]]
        if m.get("error") or not m["calls"] or not m["quiet"] or w["recording_begging"] is None or w["recording_begging"] >= self.cut:
            return None
        good = ((w["crow"] >= 0.5) & (w["rival"] < w["crow"]) & (w["other"] < 0.25) & (w["rattle"] < 0) & (w["begging"] < self.cut))
        starts, c = np.asarray(w["start"])[good], {k: np.asarray(v, float) for k, v in m["calls"].items()}
        middle = (c["start"] + c["end"]) / 2
        chosen = np.array([((starts <= t) & (t < starts + 3)).any() for t in middle], bool) & (c["isolated"] > 0)
        chosen &= (c["duration_ms"] >= 60) & (c["duration_ms"] <= 800) & (c["centroid_hz"] >= 1000) & (c["centroid_hz"] <= 2400)
        hiss = np.median([q["centroid_hz"] for q in m["quiet"]])
        if chosen.sum() < 2 or hiss < 1:
            return None
        pitch = c["pitch_hz"][chosen][np.isfinite(c["pitch_hz"][chosen])]
        return {**r, "pitch_log": float(np.log2(np.median(pitch))) if len(pitch) > 1 else np.nan, "starts": c["start"][chosen].tolist(), "n": int(chosen.sum()),
                "duration_log": float(np.log2(np.median(c["duration_ms"][chosen]))),
                "snr": float(min(np.median(c["snr"][chosen]), 45)), "company": float(np.mean(w["company"][good])),
                "log_seconds": float(np.log2(min(r["duration"], 300))), "quiet_centroid": float(np.log2(hiss)),
                "quiet_tonality": float(np.median([q["tonality"] for q in m["quiet"]]))}


def same_people(archive: Archive) -> dict:
    """People in the second archive who posted the same recording to the Macaulay set, matched by date, place and call rhythm."""
    dates = defaultdict(lambda: ([], []))
    for r in archive.catalog:
        dates[r["date"]][r["half"] != "second"].append(r)

    def gaps(r):
        return np.diff(archive.calls[r["id"]].get("calls", {}).get("start", []))

    recordings, people = [], {}
    for second, macaulay in dates.values():
        for a in second:
            for b in macaulay:
                if abs(a["lat"] - b["lat"]) >= 0.5 or abs(a["lng"] - b["lng"]) >= 0.5:
                    continue
                x, y = gaps(a), gaps(b)
                if min(len(x), len(y)) < 3:
                    continue
                x, y = (np.lib.stride_tricks.sliding_window_view(v, 3) for v in (x, y))
                if (np.abs(x[:, None] - y[None]).max(axis=2) < 0.011).any():
                    recordings.append((a["id"], b["id"]))
                    people[a["who"]] = b["half"]
    return {"recordings": recordings, "people": people}


class Days:
    """A person's recording days on each side of a comparison, at most six a side."""

    def __init__(self, rows: list[dict], label, outcome: str = "duration_log", extra: tuple = ()):
        columns, groups, sides = (outcome, *NUISANCE, *extra), defaultdict(list), defaultdict(list)
        for r in rows:
            if label(r) is not None and all(np.isfinite(r[c]) for c in columns):
                groups[r["who"], r["date"], label(r)].append(r)
        for (who, date, side), members in groups.items():
            sides[who, side].append((hashlib.sha256(f"{who}{date}".encode()).digest(),
                                     [np.mean([m[c] for m in members]) for c in columns]))
        kept = [(who, side, v) for (who, side), days in sides.items() for _, v in sorted(days, key=lambda d: d[0])[:6]]
        kept.sort(key=lambda k: k[0])
        self.who = np.unique([k[0] for k in kept], return_inverse=True)[1]
        self.side = np.array([k[1] for k in kept], float)
        values = np.array([k[2] for k in kept], float)
        self.y, self.nuisance = values[:, 0], values[:, 1:]


class Fit:
    def __init__(self, days: Days, unit: float, adjusted: bool = True):
        self.who, self.people, self.raw = days.who, days.who.max() + 1, days.side
        self.y, self.test = self.centre(days.y / unit), self.centre(days.side)
        self.nuisance = self.centre(days.nuisance) if adjusted else np.zeros((len(self.y), 0))
        self.base = np.linalg.qr(self.nuisance)[0]

    def centre(self, x: np.ndarray) -> np.ndarray:
        means = np.zeros((self.people, *x.shape[1:]))
        np.add.at(means, self.who, x)
        return x - (means / np.bincount(self.who).reshape(-1, *[1] * (x.ndim - 1)))[self.who]

    def rest(self, x: np.ndarray) -> np.ndarray:
        return x - self.base @ (self.base.T @ x)

    def effect(self) -> float:
        t = self.rest(self.test)
        return float(t @ self.y / (t @ t))

    def bootstrap(self, draws: int = 3000, seed: int = 1) -> np.ndarray:
        rng, x = np.random.default_rng(seed), np.c_[self.test, self.nuisance]
        xx, xy = np.zeros((self.people, x.shape[1], x.shape[1])), np.zeros((self.people, x.shape[1]))
        np.add.at(xx, self.who, x[:, :, None] * x[:, None])
        np.add.at(xy, self.who, x * self.y[:, None])
        ridge = 1e-9 * np.eye(x.shape[1])
        weights = (np.bincount(rng.integers(0, self.people, self.people), minlength=self.people) for _ in range(draws))
        return np.array([np.linalg.solve(np.tensordot(w, xx, 1) + ridge, w @ xy)[0] for w in weights])

    def shuffled(self, rng) -> np.ndarray:
        return self.raw[np.lexsort((rng.random(len(self.raw)), self.who))]

    def p(self, draws: int = 5000, seed: int = 2) -> float:
        rng, y = np.random.default_rng(seed), self.rest(self.y)
        seen = abs(self.test @ y)
        return (1 + sum(abs(self.shuffled(rng) @ y) >= seen - 1e-12 for _ in range(draws))) / (draws + 1)

    @property
    def informative(self) -> int:
        spread = np.zeros(self.people)
        np.add.at(spread, self.who, self.test ** 2)
        return int((spread > 1e-9).sum())

    def report(self) -> dict:
        boot = self.bootstrap()
        return {"effect": self.effect(), "ci95": np.percentile(boot, [2.5, 97.5]).tolist(), "se": float(boot.std()),
                "p": self.p(), "people": self.informative, "days": len(self.y)}


class Power:
    """Known effects put into the held-out days: shuffle the season inside each person, add the effect, score by the plan."""

    def __init__(self, fit: Fit, runs: int = 200, draws: int = 400):
        self.fit, self.runs, self.draws = fit, runs, draws
        self.noise = fit.y - fit.test * fit.effect()

    def at(self, true: float) -> dict:
        rng, trials = np.random.default_rng(325), []
        for _ in range(self.runs):
            trial = object.__new__(Fit)
            trial.__dict__.update(self.fit.__dict__)
            trial.raw = self.fit.shuffled(rng)
            trial.test = trial.centre(trial.raw)
            trial.y = self.noise + true * trial.test
            low, high = np.percentile(trial.bootstrap(self.draws, int(rng.integers(1e9))), [2.5, 97.5])
            p, effect = trial.p(self.draws, int(rng.integers(1e9))), trial.effect()
            trials.append((effect, p < 0.05, effect >= 0.20 and low > 0 and p < 0.05))
        effects, found, passed = np.array(trials, float).T
        return {"mean_estimate": float(effects.mean()), "p_below_05": float(found.mean()), "passes_planned_rule": float(passed.mean())}


class Audit:
    COMPARISONS = {
        "breeding_minus_winter": ((46, 141), (305, 46)), "autumn_minus_winter": ((228, 305), (305, 46)),
        "summer_screened_minus_winter": ((157, 228), (305, 46)), "breeding_minus_autumn": ((46, 141), (228, 305)),
        "pre_laying_minus_autumn": ((46, 96), (228, 305)), "late_minus_early_winter": ((358, 46), (305, 358)),
        "late_minus_early_breeding": ((94, 141), (46, 94))}

    def __init__(self):
        self.archive = Archive()
        self.rows = self.archive.adults()
        self.links = same_people(self.archive)
        self.unit = self.spread("duration_log")

    def spread(self, outcome: str) -> float:
        winter = defaultdict(list)
        for r in self.rows:
            if r["half"] == "development" and season_side(r) == 0 and np.isfinite(r[outcome]):
                winter[r["who"], r["date"]].append(r[outcome])
        return float(np.std([np.mean(v) for v in winter.values()]))

    @cached_property
    def sets(self) -> dict[str, list[dict]]:
        fresh = [r for r in self.rows if r["who"] not in self.links["people"]]
        of = lambda rows, *halves: [r for r in rows if r["half"] in halves]
        return {"development": of(self.rows, "development"), "held_out": of(self.rows, "held_out"),
                "second_as_published": of(self.rows, "second"), "second_new_people": of(fresh, "second"),
                "held_out_and_second_as_published": of(self.rows, "held_out", "second"),
                "held_out_and_second_people_once": of(fresh, "held_out", "second"), "all_people_once": fresh}

    def fit(self, rows, label=season_side, **options) -> Fit:
        return Fit(Days(rows, label, **options), self.unit)

    @staticmethod
    def between(high: tuple, low: tuple):
        def inside(day, span):
            return span[0] <= day < span[1] if span[0] < span[1] else day >= span[0] or day < span[1]
        return lambda r: 1 if inside(r["aligned"], high) else 0 if inside(r["aligned"], low) else None

    def overlap(self) -> dict:
        people = self.links["people"]
        second = [r for r in self.rows if r["half"] == "second"]
        sides = defaultdict(set)
        for r in second:
            sides[r["who"]].add(season_side(r))
        informative = {w for w, s in sides.items() if {0, 1} <= s}
        return {"recordings_posted_twice": len(self.links["recordings"]), "people_in_both": len(people),
                "also_in": {h: sum(v == h for v in people.values()) for h in MACAULAY},
                "informative_second_archive_people": len(informative), "of_them_in_both": len(informative & set(people))}

    def comparisons(self) -> dict:
        return {name: {s: self.fit(self.sets[s], self.between(*spans)).report()
                       for s in ("held_out", "second_new_people", "all_people_once")}
                for name, spans in self.COMPARISONS.items()}

    def placebos(self) -> dict:
        labels = {"odd_or_even_day": lambda r: int(r["date"][8:]) % 2, "odd_or_even_month": lambda r: int(r["date"][5:7]) % 2,
                  "odd_or_even_winter": lambda r: (r["year"] + (r["day"] > 182)) % 2 if season_side(r) == 0 else None}
        return {n: {s: self.fit(self.sets[s], f).report() for s in ("held_out", "second_new_people", "all_people_once")}
                for n, f in labels.items()}

    def robustness(self) -> dict:
        second, out = self.sets["second_as_published"], {}
        formats = [{**r, "who": f"{r['who']}.{r['path'].rsplit('.', 1)[-1]}"} for r in second]
        out["second_same_person_same_file_format"] = self.fit(formats).report()
        for name in ("held_out", "second_new_people"):
            rows = [r for r in self.sets[name] if season_side(r) is not None]
            fit = self.fit(rows)
            weight = np.bincount(fit.who, fit.test ** 2)
            people = np.unique([r["who"] for r in rows])
            without = [self.fit([r for r in rows if r["who"] != people[i]]).effect() for i in np.flatnonzero(weight > 1e-9)]
            out[name] = {"effective_people": float(weight.sum() ** 2 / (weight ** 2).sum()),
                         "leaving_any_one_person_out": [min(without), max(without)]}
        return out

    def dawn(self) -> dict:
        waves = {f"wave{k}{f.__name__}": (k, f) for k in (1, 2) for f in (np.cos, np.sin)}

        def side(r):
            if r["after_sunrise"] is None:
                return None
            left = r["after_sunrise"] / r["phase"] - r["after_sunrise"] if r["phase"] else 12
            return 1 if abs(r["after_sunrise"]) <= 1 else 0 if min(r["after_sunrise"], left) >= 3 else None

        out = {}
        for name in ("development", "held_out", "second_as_published"):
            rows = [{**r, **{w: f(2 * np.pi * k * r["aligned"] / 365) for w, (k, f) in waves.items()}} for r in self.sets[name]]
            out[name] = Fit(Days(rows, side, "pitch_log", tuple(waves)), self.spread("pitch_log")).report()
        return out

    def power(self) -> dict:
        fit = self.fit(self.sets["held_out"])
        se, ms = float(fit.bootstrap().std()), lambda units: 190 * (2 ** (units * self.unit) - 1)
        seen, bar = 2.80 * se, 0.20 + 0.84 * se
        return {"se": se, "smallest_effect_80pct": {"units": seen, "ms_on_190": ms(seen)},
                "smallest_effect_80pct_to_pass_bar": {"units": bar, "ms_on_190": ms(bar)},
                "injected": {f"{t:g}": Power(fit).at(t) for t in (0.0, 0.137, 0.20, 0.25, 0.30)}}

    def sound(self) -> dict | None:
        target = OUT / "audit_audio.pkl"
        if not target.exists():
            return None
        audio = pickle.loads(target.read_bytes())
        clean = lambda name, key: np.array([r[key] for r in audio[name] if r and np.isfinite(r[key])])
        measured = {r["id"]: r for r in audio["widths"] if r}
        rows = []
        for r in self.rows:
            if w := measured.get(r["id"]):
                rows.append({**r, "narrow_log": np.log2(w["narrow"]), "wide_log": np.log2(w["wide"]),
                             "tail": np.log2(w["tail"]), "rise": np.log2(w["rise"])})
        sets = {"held_out": [r for r in rows if r["half"] == "held_out"],
                "second_new_people": [r for r in rows if r["half"] == "second" and r["who"] not in self.links["people"]],
                "all_people_once": [r for r in rows if r["who"] not in self.links["people"]]}
        variants = {"width_at_6_db": {"outcome": "narrow_log"}, "width_at_15_db": {"outcome": "wide_log"},
                    "dying_away_10_to_20_db": {"outcome": "tail"}, "rise_20_to_10_db": {"outcome": "rise"},
                    "duration_same_recordings": {}, "duration_adjusted_for_dying_away": {"extra": ("tail",)}}
        twins, strangers = (np.array([x for x in audio[k] if x is not None]) for k in ("twins", "strangers"))
        stretch, noise = clean("probe", "stretch"), clean("probe", "noise")
        return {"same_file_correlation": {"pairs": len(twins), "median": float(np.median(twins)), "above_0.8": int((twins > 0.8).sum()),
                                          "mismatched_pairs_median": float(np.median(strangers)), "mismatched_above_0.8": int((strangers > 0.8).sum())},
                "stretch_7pct": {"recordings": len(stretch), "true_log2": float(np.log2(1.07)), "median": float(np.median(stretch)),
                                 "mean": float(stretch.mean()), "se": float(stretch.std() / np.sqrt(len(stretch)))},
                "noise_up_6_db": {"recordings": len(noise), "mean_units": float(noise.mean() / self.unit),
                                  "se_units": float(noise.std() / np.sqrt(len(noise)) / self.unit)},
                "season_by_width": {v: {s: self.fit(sets[s], **o).report() for s in sets} for v, o in variants.items()}}

    def report(self) -> dict:
        return {"unit_log2": self.unit, "recordings": len(self.rows), "calls": sum(r["n"] for r in self.rows),
                "primary": {name: self.fit(rows).report() for name, rows in self.sets.items()},
                "same_people": self.overlap(), "is_it_breeding": self.comparisons(), "placebos": self.placebos(),
                "robustness": self.robustness(), "pitch_at_dawn": self.dawn(),
                "power": self.power(), "sound": self.sound()}


def rounded(value):
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, list):
        return [rounded(v) for v in value]
    return float(f"{value:.4g}") if isinstance(value, float) else value


if __name__ == "__main__":
    result = rounded(Audit().report())
    (HERE / "audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=1))
