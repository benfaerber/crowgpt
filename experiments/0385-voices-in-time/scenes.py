import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0374-hearing-partners")]
from candidates import np  # isort: skip

from collections import defaultdict
from dataclasses import dataclass

from rooks import DATA, SECOND
from stream import OUT as LEVELS
from stream import STEP
from twotimes import YEARS

OUT = DATA / "experiments" / HERE.name
LENGTH = 112
BATCH = 24
METHODS = ("random", "natural")
CATEGORIES = 22


def slots(names):
    if set(names) != set(YEARS):
        raise ValueError("Missing colony")
    return {(y, name): j for j, (y, name) in enumerate((y, s) for y in YEARS for s in names[y])}


def floor_db(raw):
    return np.quantile(raw[::5], 0.2, axis=0).astype("f") / 4


def encode(level, floor):
    above = np.clip(level / 15, -1.5, 4)
    db = level + floor
    relative = np.clip((db - db.max(-1, keepdims=True)) / 25, -2, 0)
    return np.concatenate([above, relative], axis=-1).astype("f")


def call_slice(mark, n):
    lo = max(0, mark.start // STEP)
    hi = min(n, (mark.end + STEP - 1) // STEP)
    return lo, hi


def annotate(y, idx, a, b):
    # First half of columns indicate activity, second half mark the onset.
    y[max(a, 0) : min(b, len(y)), idx] = 1
    y[max(a - 2, 0) : max(min(a + 3, len(y)), 0), CATEGORIES + idx] = 1


def isolated(marks, end):
    previous = 0
    for i, m in enumerate(marks):
        next_start = marks[i + 1].start if i + 1 < len(marks) else end
        margin = min(m.start - previous, next_start - m.end)
        previous = max(previous, m.end)
        if m.call and margin >= 50000 and 80000 <= m.end - m.start <= 2 * SECOND:
            yield m


def clean_windows(mask, length=LENGTH):
    # Every candidate contains length frames plus two extra guard frames each side.
    hi = np.r_[0, mask.astype(int).cumsum()]
    start = np.arange(2, len(mask) - length - 1, 24)
    return start[hi[start + length + 2] == hi[start - 2]]


@dataclass
class Tape:
    year: int
    floor: np.ndarray
    power: np.ndarray
    back: np.ndarray
    voices: list
    where: list
    annotations: list

    @classmethod
    def load(cls, stem, marks, lookup):
        raw = np.load(LEVELS / "levels" / (stem + ".npy"), allow_pickle=False)
        if raw.shape[1] != 96:
            raise ValueError("Unexpected dimensions")
        n = len(raw)
        year = int(stem[:4])
        floor = floor_db(raw)
        p = 10 ** np.clip((raw.astype("f") / 4 - floor) / 10, -5, 9)
        mask = np.zeros(n, bool)
        events = []
        where = []
        for m in marks:
            a, b = call_slice(m, n)
            if a >= b:
                continue
            mask[a:b] = True
            # Natural windows ignore every ambiguous or unlabeled mark, including song.
            idx = lookup[year, m.name] if m.call else -1
            events.append((a, b, idx))
            if idx >= 0:
                where.append(a)
        voices = []
        for m in isolated(marks, n * STEP):
            a, b = call_slice(m, n)
            if a < 2 or b + 2 > n:
                continue
            clip = np.maximum(p[a - 2 : b + 2] - 1, 0)
            clip[:2] *= np.array([0.08, 0.5], dtype="f")[:, None]
            clip[-2:] *= np.array([0.5, 0.08], dtype="f")[:, None]
            voices.append((lookup[year, m.name], clip))
        return cls(year, floor, p, clean_windows(mask), voices, where, events)


class Scenes:
    def __init__(self, tapes):
        self.tapes = list(tapes)
        self.bg = []
        self.where = []
        self.label = {}
        pools = defaultdict(list)
        by = defaultdict(set)
        for j, tape in enumerate(tapes):
            self.bg.extend((j, a) for a in tape.back)
            self.where.extend((j, a) for a in tape.where)
            for label, clip in tape.voices:
                pools[label].append(clip)
                by[tape.year].add(label)
            self.label[j] = np.array(tape.annotations).reshape(-1, 3)
        self.pools = pools
        self.year = {}
        for y in YEARS:
            labels = np.array(sorted(by[y]))
            weights = np.array([len(pools[i]) for i in labels]) ** 0.65
            self.year[y] = labels, weights / weights.sum()
            assert len(labels) > 1
        assert self.bg and self.where

    def natural(self, x, target, valid, floor, j, rng):
        k, center = self.where[rng.integers(len(self.where))]
        tape = self.tapes[k]
        t = np.clip(center - rng.integers(16, LENGTH - 16), 0, len(tape.power) - LENGTH)
        x[j] = tape.power[t : t + LENGTH]
        floor[j] = tape.floor
        marks = self.label[k]
        use = marks[(marks[:, 0] < t + LENGTH) & (marks[:, 1] > t)]
        for a, b, idx in use:
            left, right = a - t, b - t
            if idx < 0:
                valid[j, max(0, left - 2) : min(LENGTH, right + 2)] = 0
            else:
                annotate(target[j], idx, left, right)

    def artificial(self, x, target, floor, j, rng):
        k, t = self.bg[rng.integers(len(self.bg))]
        tape = self.tapes[k]
        x[j] = tape.power[t : t + LENGTH]
        floor[j] = tape.floor
        if rng.random() < 0.18:
            return
        labels, p = self.year[tape.year]
        how_many = rng.choice([1, 2, 3, 4], p=[0.29, 0.4, 0.23, 0.08])
        selected = rng.choice(labels, size=how_many, p=p)
        for idx in selected:
            src = self.pools[idx]
            clip = src[rng.integers(len(src))]
            length = len(clip) - 4
            # Permit truncated tails and overlapping calls with independent onsets.
            a = rng.integers(2, LENGTH - min(10, length))
            n = min(len(clip), LENGTH - a + 2)
            x[j, a - 2 : a - 2 + n] += clip[:n] * 10 ** rng.uniform(-0.75, 0.5)
            annotate(target[j], idx, a, a + length)

    def draw(self, rng, natural=False, size=BATCH):
        x = np.empty((size, LENGTH, 96), dtype="f")
        target = np.zeros((size, LENGTH, CATEGORIES * 2), dtype="f")
        valid = np.ones((size, LENGTH), dtype="f")
        floor = np.empty((size, 1, 96), dtype="f")
        for j in range(size):
            if natural and j < size // 2:
                self.natural(x, target, valid, floor, j, rng)
            else:
                self.artificial(x, target, floor, j, rng)
        level = 10 * np.log10(x)
        ramp = np.linspace(0, 1, 96)
        knots = np.linspace(0, 1, 6)
        tilt = np.stack([np.interp(ramp, knots, a) for a in rng.normal(0, 2, (size, 6))]).astype("f")
        level += tilt[:, None, :]
        return encode(level, floor), target, valid
