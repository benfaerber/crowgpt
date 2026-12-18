"""Build reproducible A/C contrasts without expanding any observer initials."""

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

sys.path[:0] = [
    str(HERE.parent / k) for k in ("0364-across-the-array", "0343-voice-check", "0358-unheard-dates")
]

import re
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from arrival import OUT as DELAYS
from held import archive
from rooks import load

PATTERN = re.compile(r"^(a|c[A-Z]+)([pgn][a-z]*)(?=_|$)")


def code(event):
    m = PATTERN.match(event)
    if not m or "?" in event:
        return None
    return m[1][0], m[2]


def read(fresh=False):
    data = archive(DELAYS / ("additional.npz" if fresh else "original.npz"))
    files, groups = load()
    values = {}
    for j, (s, p, name) in enumerate(zip(data["stem"], data["row"], data["name"])):
        m = files[int(s[:4])][s][p]
        assert m.start == data["start"][j] and m.name == name
        label = code(m.event)
        if label is not None:
            values[j] = label
    data["date"] = np.array([s[:8] for s in data["stem"]])
    data["year"] = np.array([int(s[:4]) for s in data["stem"]])
    return data, groups, values


@dataclass
class Stratum:
    name: str
    stem: str
    suffix: str
    a: np.ndarray
    c: np.ndarray

    @property
    def weight(self):
        return harmonic(len(self.a), len(self.c))

    @property
    def day(self):
        return self.stem[:8]


def harmonic(a, c):
    return a * c / (a + c) if a + c > 0 else 0.0


def strata(data, values, valid=None):
    buckets = defaultdict(lambda: {"a": [], "c": []})
    for j, (category, suffix) in values.items():
        if valid is not None and not valid[j]:
            continue
        b = buckets[data["name"][j], data["stem"][j], suffix]
        b[category].append(j)
    return [
        Stratum(*k, np.array(b["a"]), np.array(b["c"]))
        for k, b in sorted(buckets.items())
        if b["a"] and b["c"]
    ]


def summary(rows):
    return {
        "birds": len({s.name for s in rows}),
        "dates": len({s.day for s in rows}),
        "strata": len(rows),
        "a": sum(len(s.a) for s in rows),
        "c": sum(len(s.c) for s in rows),
        "pairs": sum(len(s.a) * len(s.c) for s in rows),
    }


def average(values, by, weights):
    _, idx = np.unique(by, return_inverse=True)
    m = np.asarray(values)
    out = np.zeros((idx.max() + 1, *m.shape[1:]))
    w = np.asarray(weights) / np.bincount(idx, weights)[idx]
    np.add.at(out, idx, m * w.reshape(len(w), *([1] * (m.ndim - 1))))
    return out


def summarize_rows(values, rows):
    return average(values, [r.name for r in rows], [r.weight for r in rows])


def signs(n):
    if n > 22:
        raise ValueError("Too many birds for exhaustive swaps")
    return 2 * (((np.arange(2**n)[:, None] >> np.arange(n)) & 1).astype(float)) - 1
