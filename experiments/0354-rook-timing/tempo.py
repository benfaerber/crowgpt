"""Compare the tempo of one call type across dates, without sound."""

import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]


import csv
import hashlib
import itertools
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np
from rooks import DATA, SECOND, clock

DIGEST = "73d8449290feaaeb42ed649621b686b591634af7e794f100653f4cf989afd88b"


@dataclass(frozen=True)
class Call:
    file: str
    start: int
    end: int
    bird: str
    tree: str

    @property
    def day(self):
        return Path(self.file).name[:8]


def read_wild():
    path = DATA / "experiments" / HERE.name / "tableau_vocs.tsv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError(f"Check the label set at {path}")
    groups = defaultdict(lambda: defaultdict(list))
    with path.open(newline="") as src:
        for r in csv.DictReader(src, delimiter="\t"):
            m = Call(r["file"], clock(r["start"]), clock(r["end"]), r["source"], r["subgroup"])
            assert m.start < m.end
            groups[r["colony"]][m.file].append(m)
    named = [
        group
        for group in groups.values()
        if any(row.tree != "NA" for file in group.values() for row in file)
    ]
    assert len(named) == 2
    result = {}
    for name, group in zip("AB", sorted(named, key=len, reverse=True)):
        result[name] = [
            sorted(rows, key=lambda x: (x.start, x.end)) for _, rows in sorted(group.items())
        ]
        assert all((m.tree == "NA") == (m.bird == "Inc") for file in group.values() for m in file)
    return result


def overview(files):
    switches = []
    for records in files:
        for i, m in enumerate(records):
            if m.tree == "NA":
                continue
            for n in records[i + 1 :]:
                lag = n.start - m.start
                if lag > 12 * SECOND:
                    break
                if n.tree != "NA" and m.bird != n.bird:
                    switches.append(lag)
    return {
        "files": len(files),
        "dates": len({file[0].day for file in files}),
        "annotated": sum(map(len, files)),
        "named": sum(m.tree != "NA" for file in files for m in file),
        "birds": len({m.bird for file in files for m in file if m.tree != "NA"}),
        "cross_within_one": sum(t <= SECOND for t in switches),
        "cross_2_12": sum(t > 2 * SECOND for t in switches),
    }


def intervals(records, maximum=2, skip_first=False):
    length = 0
    for m, n in itertools.pairwise(records):
        dt = n.start - m.start
        if n.bird == m.bird and m.tree != "NA" and 350000 <= dt <= round(maximum * SECOND):
            if not skip_first or length:
                yield m, (dt, n.start - m.end, m.end - m.start)
            length += 1
        else:
            length = 0


@dataclass
class Profiles:
    day: np.ndarray
    bird: np.ndarray
    tree: np.ndarray
    values: np.ndarray
    counts: np.ndarray

    @classmethod
    def build(cls, files, maximum=2, minimum=3, skip_first=False, use_mean=False, feature=0):
        rows = defaultdict(list)
        trees = {}
        for file in files:
            for m, x in intervals(file, maximum, skip_first):
                if x[feature] > 0:
                    rows[m.day, m.bird].append(np.log(x[feature] / SECOND))
                assert trees.setdefault(m.bird, m.tree) == m.tree
        aggregate = np.mean if use_mean else np.median
        body = [
            (d, k, trees[k], aggregate(vals), len(vals))
            for (d, k), vals in sorted(rows.items())
            if len(vals) >= minimum
        ]
        if not body:
            return cls(*(np.array([]) for _ in range(5)))
        return cls(*(np.asarray(v) for v in zip(*body)))

    def shuffle(self, rng, draws):
        samples = np.tile(self.values[None, :], (draws, 1))
        for d in np.unique(self.day):
            ix = np.flatnonzero(self.day == d)
            order = rng.random((draws, len(ix))).argsort(axis=1)
            samples[:, ix] = self.values[ix[order]]
        return samples

    def trials(self, same_tree=False, both_dates=False):
        rows = []
        for k in np.unique(self.bird):
            for pair, (i, j) in enumerate(itertools.combinations(np.flatnonzero(self.bird == k), 2)):
                for a, b in ((i, j), (j, i)):
                    rivals = (self.day == self.day[b]) & (self.bird != k)
                    if same_tree:
                        rivals &= self.tree == self.tree[b]
                    if both_dates:
                        rivals &= np.isin(self.bird, self.bird[self.day == self.day[a]])
                    rows.extend((str(k), pair, int(a), int(b), int(r)) for r in np.flatnonzero(rivals))
        return rows


class Challenge:
    def __init__(self, rows):
        by_direction = Counter((bird, p, a) for bird, p, a, b, r in rows)
        directions = Counter((bird, p) for bird, p, a in by_direction)
        pairs = Counter(bird for bird, p in directions)
        bird_index = {k: i for i, k in enumerate(pairs)}
        self.birds = len(pairs)
        self.unit = np.array([bird_index[k] for k, *_ in rows])
        self.w = np.array(
            [1 / (by_direction[k, p, a] * directions[k, p] * pairs[k]) for k, p, a, _, _ in rows]
        )
        self.indices = np.array([t[2:] for t in rows], int).reshape(-1, 3).T
        self.support = {
            "birds": self.birds,
            "comparisons": len(rows),
            "date_pairs": len(directions),
            "directions": len(by_direction),
            "one_rival": sum(n == 1 for n in by_direction.values()),
        }
        if self.birds:
            np.testing.assert_allclose(np.bincount(self.unit, self.w), 1)

    def wins(self, data):
        a, b, r = self.indices
        diff = np.abs(data[..., a] - data[..., r]) - np.abs(data[..., a] - data[..., b])
        return 0.5 + 0.5 * np.sign(diff)

    def scores(self, data):
        return np.bincount(self.unit, weights=self.w * self.wins(data)) if self.birds else np.array([])

    def null(self, samples):
        return self.wins(samples) @ self.w
