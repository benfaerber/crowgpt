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

sys.path[:0] = [str(HERE.parent / "0369-find-two-voices")]

from twotimes import args  # isort: skip

from dataclasses import replace

import numpy as np
from choruses import participants
from rooks import DATA, SECOND

OUT = DATA / "experiments" / HERE.name


def settings():
    batch = args()
    return replace(batch, dest=OUT / batch.dest.name)


def labels(g, events, length):
    prior = 0
    for j, m in enumerate(events):
        margin = min(m.start - prior, (events[j + 1].start if j + 1 < len(events) else length) - m.end)
        prior = max(prior, m.end)
        party = participants(g, m)
        if len(party) < 2 or m.end - m.start < 80000 or m.end > length:
            continue
        tag = np.isin(np.arange(g.size), party)
        yield m.start, m.end, margin, tag


def collection(files, groups, year, batch, lengths):
    events = []
    for s in batch.stems:
        if s.startswith(str(year)):
            for a, b, guard, names in labels(groups[year], files[year][s], lengths[s]):
                events.append({"stem": s, "start": a, "end": b, "margin": guard, "names": names})
    return {k: np.stack([r[k] for r in events]) for k in events[0]}


def qualified(data):
    length = data["end"] - data["start"]
    return (data["margin"] >= 50000) & (length <= 2 * SECOND) & (length >= 160000)


def winners(z, n):
    return np.argsort(-z, axis=1, kind="stable")[:, :n]


def hits(data, mode, n):
    ind = winners(data[mode], n)
    return np.take_along_axis(data["names"], ind, axis=1).sum(1)
