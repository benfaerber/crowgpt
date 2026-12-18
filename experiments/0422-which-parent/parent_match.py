"""Compare timing with each of the two adults in the same group."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0421-twins")]
import sibling_match as sm  # isort: skip

from collections import defaultdict
from itertools import pairwise

import numpy as np


def adjacency(session, limit, tag):
    events = session.calls
    before = -1
    pairs = []
    for i, (a, b) in enumerate(pairwise(events)):
        unique = i + 2 >= len(events) or events[i + 2].start != b.start
        change = a.who != b.who and a.valid and b.valid
        allowed = not tag or (a.label and b.label)
        if unique and change and allowed and before <= a.start and 0 <= b.start - a.end <= limit:
            pairs.append((a, b))
        before = max(before, a.end)
    assert [(a.who, b.who, b.start - a.end) for a, b in pairs] == list(
        sm.kt.replies(session, limit=limit, tag=tag)
    )
    return pairs


def values(sessions, young, early, limit=7000, mode="delay", tag=False, alternate=False):
    stats = [[], []]
    counts = [[], []]
    for s in sessions:
        if s.column == 0 or s.adult < 0 or young not in s.children:
            continue
        train = s.column % 2 == 1 if alternate else s.column < 5
        if train != early:
            continue
        target = 2 if mode == "reverse" else young
        counts[s.adult].append(sum(c.valid and c.who == target for c in s.calls))
        for a, b in adjacency(s, limit, tag):
            if b.who != target:
                continue
            value = {"opening": a.end - a.start, "answer": b.end - b.start}.get(mode, b.start - a.end)
            stats[s.adult].append(min(value, limit))
    return [np.array(t, int) for t in stats], [float(np.mean(v)) if v else None for v in counts]


def compare(sessions, cross=False, limit=7000, **opts):
    groups = defaultdict(list)
    for s in sessions:
        groups[s.family].append(s)
    results = []
    for k, rows in groups.items():
        for j in range(2):
            a = values(rows, j, True, limit, **opts)
            b = values(rows, 1 - j if cross else j, False, limit, **opts)
            results.append({"cohort": k, "young": j, **sm.match(a, b, limit)})
    units = sorted({r["cohort"] for r in results if r["scored"]})
    out = {"cohorts": len(units), "decisions": sum(r["scored"] for r in results), "rows": results}
    if units:
        for name in ("profile", "median", "one", "rate"):
            means = [
                float(np.mean([r[name] for r in results if r["scored"] and r["cohort"] == k]))
                for k in units
            ]
            out[name] = {"score": float(np.mean(means)), "p": sm.exact(means), "values": means}
    return out
