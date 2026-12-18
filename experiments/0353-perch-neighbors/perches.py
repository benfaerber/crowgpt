"""Score a network reconstructed without using any call times."""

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


import hashlib
import itertools
import json
from collections import Counter
from dataclasses import dataclass

import numpy as np
from rooks import DATA

DIGEST = "e9928b6f2747afbadb5abb6fe8ef703e0c2655e561c53b1deb51031f6650975d"
LATER = ("Brain", "Siobhan")


def scans(g):
    graph = DATA / "experiments" / HERE.name / "edges.json"
    if hashlib.sha256(graph.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected graph, check the trace and publication first")
    observed = np.zeros((g.size, g.size))
    for key, (tie, w) in json.loads(graph.read_bytes()).items():
        i, j = map(g.names.index, key.split("-"))
        observed[i, j] = observed[j, i] = w * tie
    assert np.count_nonzero(observed) == 122
    assert all(observed[i, j] > 0 for i, partners in g.partners.items() for j in partners)
    return observed


def maps(g):
    """All ways to relabel without changing sex and the mating graph."""
    classes = {}
    for unit in list(g.units) + [(i,) for i in range(g.size) if i not in g.partners]:
        key = tuple(sorted(g.sex[i] for i in unit))
        classes.setdefault(key, []).append(unit)
    orders = [np.arange(g.size)]
    for units in classes.values():
        new = []
        for shuffled in itertools.permutations(units):
            choices = []
            for x, y in zip(units, shuffled):
                choices.append(
                    [
                        p
                        for p in itertools.permutations(y)
                        if all(g.sex[i] == g.sex[j] for i, j in zip(x, p))
                    ]
                )
            for lineup in itertools.product(*choices):
                for prev in orders:
                    target = prev.copy()
                    for old, replacement in zip(units, lineup):
                        target[list(old)] = replacement
                    new.append(target)
        orders = new
    return np.stack(orders)


@dataclass
class Contest:
    focal: np.ndarray
    target: np.ndarray
    rival: np.ndarray
    weight: np.ndarray

    def __call__(self, x):
        # Candidate pairings may share a focal bird and the timing score is symmetric.
        diff = x[..., self.focal, self.target] - x[..., self.focal, self.rival]
        return (0.5 + np.sign(diff) / 2) @ self.weight

    def stats(self):
        return {
            "birds": len(set(self.focal)),
            "ordered_targets": len(set(zip(self.focal, self.target))),
            "comparisons": len(self.focal),
        }


def contest(g, observed, mates=False, same_sex=False, remove=(), strongest=False):
    """Equal weight per eligible bird, then eligible target, then rival."""
    rows = []
    pair = frozenset(g.names.index(n) for n in LATER if n in g.names)
    for i in range(g.size):
        if i in remove:
            continue
        others = [
            k
            for k in range(g.size)
            if k not in remove
            and i != k
            and k not in g.partners.get(i, ())
            and frozenset((i, k)) != pair
        ]
        connected = [k for k in others if observed[i, k] > 0]
        if mates:
            targets = g.partners.get(i, ())
            alternatives = connected
        else:
            targets = connected
            alternatives = [k for k in others if not observed[i, k]]
        for j in targets:
            if j in remove:
                continue
            possible = [k for k in alternatives if not same_sex or g.sex[k] == g.sex[j]]
            if strongest and possible:
                high = max(observed[i, k] for k in possible)
                possible = [k for k in possible if observed[i, k] == high]
            rows.extend((i, j, k) for k in possible)
    if not rows:
        raise ValueError("No contrasts")
    count = Counter((i, j) for i, j, _ in rows)
    per_bird = Counter(i for i, j in count)
    w = np.array([1 / (len(per_bird) * per_bird[i] * count[i, j]) for i, j, k in rows])
    assert np.isclose(w.sum(), 1)
    return Contest(*np.array(rows).T, w)
