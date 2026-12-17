"""What the audit reads: cached windows, cached checklists and BirdNET's last
layer. Shares no code with run.py, checklists.py or outings.py."""

import hashlib
import json
import math
import os
import re
from functools import cached_property
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data"))
CACHE = DATA / "experiments" / "0329-who-else-was-there"
FOLDERS = (CACHE / "windows", DATA / "experiments" / "0119-call-consequences" / "windows")
RAPTOR_GROUPS = re.compile(r"^(Osprey|Hawks, Eagles, and Kites|Barn-Owls|Owls|Falcons and Caracaras)$")
MISSED_RAPTORS = frozenset(
    "accipi buteo hawk falcon eagle1 owl1 diurap1 reshaw2 reshaw4 reshaw5 rethaw4 rethaw8 frthaw1 hrthaw1 "
    "wrthaw1 erthaw1 osprey1 amekes1 amekes7 perfal1 shshaw2 crecar1 y00612".split()
)
GRID = (0.0003, 0.001, 0.003, 0.01, 0.03)


def number(text: str) -> int:
    return int(hashlib.sha256(text.encode()).hexdigest(), 16)


class Windows:
    FIELDS = {"embedding": "embedding", "crow": "american_crow", "corvid": "corvid", "raptor": "raptor",
              "start": "start", "noise": "noise_p10_db", "level": "crow_rms_db"}

    def __init__(self, recordings: list[dict]):
        columns = {name: [] for name in self.FIELDS}
        recording, checklist = [], []
        for row in recordings:
            path = next((f / f"r{row['id']}.npz" for f in FOLDERS if (f / f"r{row['id']}.npz").exists()), None)
            if path is None:
                continue
            with np.load(path) as saved:
                for name, field in self.FIELDS.items():
                    columns[name].append(saved[field])
            recording += [row["id"]] * len(columns["crow"][-1])
            checklist += [row["checklist"]] * len(columns["crow"][-1])
        for name, parts in columns.items():
            setattr(self, name, np.concatenate(parts))
        self.recording, self.checklist = np.array(recording), np.array(checklist)
        self.is_call = (self.raptor < 0.1) & (self.crow >= 0.25)
        self.is_quiet = (self.raptor < 0.1) & (self.corvid < 0.05)


class Checklists:
    def __init__(self, names: list[str]):
        self.raw = {name: json.loads((CACHE / "checklists" / f"{name}.json").read_text()) for name in names}
        self.raptor_codes = {
            row["speciesCode"] for row in json.loads((CACHE / "taxonomy.json").read_text())
            if RAPTOR_GROUPS.match(row.get("familyComName") or "")
        }

    def raptor(self, name: str, corrected: bool) -> bool:
        wanted = self.raptor_codes | MISSED_RAPTORS if corrected else self.raptor_codes
        return any(o["speciesCode"] in wanted and not (corrected and o["howManyStr"] == "0") for o in self.raw[name]["obs"])

    def complete(self, name: str) -> bool:
        return self.raw[name]["allObsReported"] is True

    def short(self, name: str) -> bool:
        raw = self.raw[name]
        hours, km = raw.get("durationHrs"), raw.get("effortDistanceKm") or 0
        return self.complete(name) and hours is not None and hours <= 0.5 and km <= 1

    def crows(self, name: str) -> float:
        count = next((o["howManyStr"] for o in self.raw[name]["obs"] if o["speciesCode"] == "amecro"), "X")
        return float(count) if count.isdigit() else math.nan

    def circumstances(self, name: str) -> list[float]:
        raw = self.raw[name]
        month = 2 * math.pi * int(raw["obsDt"][5:7]) / 12
        clock = raw["obsDt"][11:] if raw["obsTimeValid"] else "12:00"
        hour = 2 * math.pi * (int(clock[:2]) + int(clock[3:5]) / 60) / 24
        crows = self.crows(name)
        return [
            0.0 if math.isnan(crows) else math.log1p(crows), float(math.isnan(crows)),
            math.log1p(raw.get("durationHrs") or 0), math.log1p(raw.get("effortDistanceKm") or 0),
            math.log1p(len(raw["obs"])), math.sin(month), math.cos(month), math.sin(hour), math.cos(hour),
        ]


class Corpus:
    """One row per outing: who, what was reported, mean call, mean background."""

    def __init__(self):
        listed = set(json.loads((CACHE / "worklist.json").read_text()))
        catalogue = [row for row in json.loads((CACHE / "catalogue.json").read_text()) if row["checklist"] in listed]
        self.windows = Windows(catalogue)
        observer = {row["checklist"]: row["observer"] for row in catalogue}
        self.names = np.array(sorted(listed))
        self.observer = np.array([observer[name] for name in self.names])
        self.checklists = Checklists(list(self.names))
        self.position = {name: i for i, name in enumerate(self.names)}
        self.row = np.array([self.position[name] for name in self.windows.checklist])
        self.calls = self.mean_over(self.windows.is_call)
        self.quiet = self.mean_over(self.windows.is_quiet)
        self.short = np.array([self.checklists.short(name) for name in self.names])
        self.complete = np.array([self.checklists.complete(name) for name in self.names])
        self.raptor_published = np.array([self.checklists.raptor(name, False) for name in self.names])
        self.raptor = np.array([self.checklists.raptor(name, True) for name in self.names])
        self.crows = np.array([self.checklists.crows(name) for name in self.names])
        self.circumstances = np.array([self.checklists.circumstances(name) for name in self.names])

    def mean_over(self, keep: np.ndarray) -> np.ndarray:
        total = np.zeros((len(self.names), self.windows.embedding.shape[1]))
        np.add.at(total, self.row[keep], self.windows.embedding[keep])
        return total / np.maximum(np.bincount(self.row[keep], minlength=len(self.names)), 1)[:, None]

    @cached_property
    def test_side(self) -> np.ndarray:
        return np.array([number(person) % 2 == 1 for person in self.observer])

    @cached_property
    def fold(self) -> np.ndarray:
        return np.array([number("fold" + person) % 5 for person in self.observer])


class Within:
    """Everything here happens inside one observer at a time."""

    @staticmethod
    def centre(values: np.ndarray, people: np.ndarray) -> np.ndarray:
        _, who = np.unique(people, return_inverse=True)
        size = np.bincount(who)
        if values.ndim == 1:
            return values - (np.bincount(who, values) / size)[who]
        total = np.zeros((len(size), values.shape[1]))
        np.add.at(total, who, values)
        return values - (total / size[:, None])[who]

    @staticmethod
    def both_kinds(label: np.ndarray, people: np.ndarray) -> np.ndarray:
        _, who = np.unique(people, return_inverse=True)
        share = np.bincount(who, label) / np.bincount(who)
        return ((share > 0) & (share < 1))[who]

    @staticmethod
    def auc(score: np.ndarray, label: np.ndarray, people: np.ndarray) -> np.ndarray:
        wins = []
        for person in np.unique(people):
            yes, no = score[(people == person) & label], score[(people == person) & ~label]
            if len(yes) and len(no):
                gap = yes[:, None] - no[None, :]
                wins.append(((gap > 0) + 0.5 * (gap == 0)).mean())
        return np.array(wins)


def interval(values: np.ndarray, rounds: int = 5000, seed: int = 1) -> dict:
    picks = np.random.default_rng(seed).integers(0, len(values), (rounds, len(values)))
    low, high = np.percentile(values[picks].mean(axis=1), [2.5, 97.5])
    return {"mean": round(float(values.mean()), 4), "low": round(float(low), 4),
            "high": round(float(high), 4), "observers": len(values)}


class Ranker:
    """The published recipe, written again: centred, standardised, every
    observer weighing the same, penalty chosen on folds of observers."""

    def __init__(self, grid: tuple = GRID):
        self.grid = grid

    def train(self, sound: np.ndarray, label: np.ndarray, people: np.ndarray, fold: np.ndarray) -> "Ranker":
        self.curve = {}
        for penalty in self.grid if len(self.grid) > 1 else ():
            score = np.zeros(len(label))
            for f in np.unique(fold):
                out = fold == f
                score[out] = self.fit(sound[~out], label[~out], people[~out], penalty)(sound[out], people[out])
            self.curve[penalty] = float(Within.auc(score, label, people).mean())
        self.penalty = max(self.curve, key=self.curve.get) if self.curve else self.grid[0]
        return self.fit(sound, label, people, self.penalty)

    def fit(self, sound: np.ndarray, label: np.ndarray, people: np.ndarray, penalty: float) -> "Ranker":
        centred = Within.centre(sound, people)
        self.middle, self.spread = centred.mean(axis=0), centred.std(axis=0)
        self.spread[self.spread == 0] = 1
        _, who = np.unique(people, return_inverse=True)
        model = LogisticRegression(C=penalty, class_weight="balanced", max_iter=3000)
        model.fit((centred - self.middle) / self.spread, label, sample_weight=1 / np.bincount(who)[who])
        self.direction = model.coef_[0]
        return self

    def __call__(self, sound: np.ndarray, people: np.ndarray) -> np.ndarray:
        return (Within.centre(sound, people) - self.middle) / self.spread @ self.direction
