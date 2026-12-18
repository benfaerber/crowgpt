"""Read the original label tables. All times are integers in microseconds."""

import csv
import hashlib
import os
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
SOURCE = DATA / "research" / "outside-rook-identity-context"
LABEL_SHA = "9a6dfda46b5e9ebd13b6af34eeb33d1b0bb56ed0056cdfd4c85a71f0e8e3c2f8"
SECOND = 1_000_000
# Table S1. Do not infer social status from the comments or the calls.
UNITS = {
    2020: (
        ("Bashir", "Gigi"),
        ("Jolene", "Osiris"),
        ("Jonas", "Merlin"),
        ("Elie", "Feisty", "Tom"),
        ("Brain", "Kafka", "Pomme"),
    ),
    2022: (("Bussell", "Fry"), ("Cassandra", "Leo")),
}
UNITS[2021] = UNITS[2020][:4] + (("Kafka", "Pomme"),)
UNKNOWN = {"Ignore", "Inc", "Pls"}


@dataclass(frozen=True)
class Mark:
    start: int
    end: int
    name: str
    song: bool
    event: str = ""
    comment: str = ""

    @property
    def call(self):
        return self.name not in UNKNOWN and not self.song


@dataclass
class Group:
    names: tuple
    sex: tuple
    units: tuple

    @property
    def size(self):
        return len(self.names)

    @property
    def partners(self):
        return {i: tuple(j for j in unit if j != i) for unit in self.units for i in unit}

    def comparisons(self, match_sex=True):
        """Each focal, mate, alternative set and weight within the focal."""
        for i, mates in self.partners.items():
            for j in mates:
                choices = [
                    k
                    for k in range(self.size)
                    if k != i and k not in mates and (not match_sex or self.sex[k] == self.sex[j])
                ]
                if not choices:
                    raise ValueError("No alternative for this link")
                yield i, j, choices, 1 / len(mates)

    def without(self, unit):
        keep = [i for i in range(self.size) if i not in unit]
        remaining = tuple(tuple(keep.index(i) for i in u) for u in self.units if u != unit)
        return Group(
            tuple(self.names[i] for i in keep), tuple(self.sex[i] for i in keep), remaining
        ), keep

    def relabel(self, rng, n):
        order = np.tile(np.arange(self.size), (n, 1))
        for sex in sorted(set(self.sex)):
            use = np.flatnonzero(np.array(self.sex) == sex)
            order[:, use] = use[rng.random((n, len(use))).argsort(axis=1)]
        return order


def clock(string):
    return round(Decimal(string) * SECOND)


def load():
    paths = sorted((SOURCE / "labels" / "clean_labels").glob("*.tsv"))
    sha = hashlib.sha256()
    files = defaultdict(dict)
    sex = defaultdict(dict)
    for path in paths:
        sha.update(path.read_bytes())
        year = int(path.stem[:4])
        events = []
        with path.open(newline="") as src:
            for row in csv.DictReader(src, delimiter="\t"):
                name = row["Source"]
                if name not in UNKNOWN:
                    previous = sex[year].setdefault(name, row["Sex"])
                    assert previous == row["Sex"] in ("Male", "Female")
                assert row["Song"] in ("FALSE", "TRUE")
                mark = Mark(
                    clock(row["Start"]),
                    clock(row["End"]),
                    name,
                    row["Song"] == "TRUE",
                    row["Event"],
                    row["Comment"],
                )
                assert 0 <= mark.start <= mark.end
                events.append(mark)
        files[year][path.stem] = sorted(events, key=lambda m: (m.start, m.end))
    if sha.hexdigest() != LABEL_SHA:
        raise ValueError(f"Check the label set in {SOURCE} before running")
    assert sum(len(v) for year in files.values() for v in year.values()) == 31148
    assert all(sex[2020][k] == v for k, v in sex[2021].items())
    groups = {}
    for year, units in UNITS.items():
        roster = sex[2020] if year == 2021 else sex[year]
        names = tuple(sorted(k for k in roster if year != 2021 or k != "Brain"))
        groups[year] = Group(
            names,
            tuple(roster[k] for k in names),
            tuple(tuple(names.index(k) for k in u) for u in units),
        )
    return files, groups


def schedule(group, events, mode="all"):
    """Compute symmetric counts. In 'adjacent' even unknowns and songs block adjacency."""
    idx = {name: i for i, name in enumerate(group.names)}
    selected = []
    last = {}
    for p, m in enumerate(events):
        if not m.call or m.name not in idx:
            continue
        i = idx[m.name]
        prior = last.get(i, -10 * SECOND)
        last[i] = m.end
        if mode == "opening" and (m.start - prior < 5 * SECOND or m.start < 5 * SECOND):
            continue
        selected.append((p, i, m.start, m.end))
    n = np.bincount([t[1] for t in selected], minlength=group.size)
    close = np.zeros((group.size, group.size), dtype=np.int64)
    later = np.zeros_like(close)
    seen = set()
    for a, (p, i, start, end) in enumerate(selected):
        for b in range(a + 1, len(selected)):
            q, j, when, _ = selected[b]
            lag = when - start
            if mode == "adjacent":
                if q != p + 1:
                    break
                if i != j and 0 <= when - end <= SECOND // 2:
                    close[i, j] += 1
                break
            if lag > 12 * SECOND:
                break
            if i == j or (mode == "guard" and lag < SECOND // 10):
                continue
            if SECOND < lag <= 2 * SECOND:
                continue
            if mode == "cap":
                # One directed coincidence per pair per starting clock second per band.
                key = (i, j, start // SECOND, lag <= SECOND)
                if key in seen:
                    continue
                seen.add(key)
            if lag <= SECOND:
                close[i, j] += 1
            else:
                later[i, j] += 1
    return np.stack([np.diag(n), close + close.T, later + later.T])


def by_day(group, files, mode="all"):
    counts = {}
    for path, events in sorted(files.items()):
        key = path[:8]
        if key not in counts:
            counts[key] = np.zeros((3, group.size, group.size), dtype=np.int64)
        counts[key] += schedule(group, events, mode)
    return np.stack(list(counts.values()))


def features(counts):
    """Input (..., 3, birds, birds), possibly a batch of date resamples."""
    n = counts[..., 0, :, :].diagonal(axis1=-2, axis2=-1)
    scale = np.sqrt(np.maximum(n[..., :, None] * n[..., None, :], 1))
    close, later = counts[..., 1, :, :], counts[..., 2, :, :]
    return np.stack([close / scale, later / scale, (close + 1) / (1 + later / 10)], axis=-3)


def score(group, x, order=None, match_sex=True, first=False):
    """Broadcast over matrices or evaluate a batch of sex-preserving graph draws."""
    total = 0.0
    for i, j, rivals, weight in group.comparisons(match_sex):
        if order is None:
            diff = x[..., i, j, None] - x[..., i, rivals]
        else:
            row = order[:, i]
            diff = x[..., row, order[:, j], None] - x[..., row[:, None], order[:, rivals]]
        if first:
            wins = (diff.min(axis=-1) >= 0) / (1 + (diff == 0).sum(axis=-1))
        else:
            wins = (0.5 + 0.5 * np.sign(diff)).mean(axis=-1)
        total = total + wins * weight
    return total / len(group.partners)
