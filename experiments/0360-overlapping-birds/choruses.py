"""Recover participant sets, without assigning onsets or order within a group."""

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

sys.path.extend([str(HERE.parent / "0355-first-entry"), str(HERE.parent / "0343-voice-check")])

import itertools
import re
from collections import Counter
from dataclasses import dataclass

import numpy as np
from entries import Contrast
from rooks import SECOND

UNCERTAIN = re.compile(
    r"\?|(?<![a-z])(unseen|inc|unknown|or|sing|possibly|probably|uncertain|maybe)(?![a-z])",
    re.IGNORECASE,
)


def participants(g, m, mode="main"):
    """No inference from initials, context, spelling corrections, or nested names."""
    if m.name != "Pls" or m.song or UNCERTAIN.search(m.comment):
        return ()
    labels = [s.strip(" _") for s in m.comment.split(",")]
    if len(labels) < 2:
        return ()
    names = [s if mode == "bare" else s.split("_", 1)[0] for s in labels]
    roster = g.names
    if mode == "ignore_case":
        roster = tuple(n.casefold() for n in roster)
        names = [n.casefold() for n in names]
    if not all(s in roster for s in names) or len(set(names)) != len(names):
        return ()
    return tuple(sorted(roster.index(s) for s in names))


def limits(marks):
    """A half-open boundary shared with the next sound is clear."""
    left = 0
    ok = []
    for p, m in enumerate(marks):
        ok.append(left <= m.start and (p + 1 == len(marks) or marks[p + 1].start >= m.end))
        left = max(left, m.end)
    return ok


@dataclass(frozen=True)
class Event:
    start: int
    span: int
    birds: tuple
    kind: str
    clear: bool
    in_group: bool


def events(g, marks, mode="main"):
    free = limits(marks)
    for p, m in enumerate(marks):
        if m.name == "Pls":
            group = participants(g, m, mode)
            if group:
                yield Event(m.start, m.end - m.start, group, "group", free[p], False)
        if p + 1 == len(marks) or not m.call or m.name not in g.names:
            continue
        n = marks[p + 1]
        if not n.call or n.name not in g.names or n.name == m.name:
            continue
        gap = n.start - m.end
        if gap > SECOND // 2:
            continue
        linked = "pls" in (m.event + " " + n.event).lower()
        dyad = tuple(sorted((g.names.index(m.name), g.names.index(n.name))))
        clean = bool(free[p] and free[p + 1])
        yield Event(
            m.start, max(m.end, n.end) - m.start, dyad, "overlap" if gap < 0 else "quick", clean, linked
        )


def details(g, files):
    out = Counter()
    for marks in files.values():
        for m in marks:
            if m.name != "Pls":
                continue
            p = participants(g, m)
            out["all"] += 1
            if len(p) == 2:
                out["two"] += 1
                out["two_one_second"] += int(m.end - m.start <= SECOND)
                out["two_bare"] += int(bool(participants(g, m, "bare")))
            elif len(p) > 2:
                out["three_or_more"] += 1
            else:
                out["excluded"] += 1
    return dict(out)


def paired(g, files, mode="main"):
    dates = sorted({s[:8] for s in files})
    n = np.zeros((len(dates), g.size, 2, g.size), int)
    for stem, marks in files.items():
        day = dates.index(stem[:8])
        last = {}
        for e in events(g, marks, mode):
            if len(e.birds) != 2:
                continue
            if e.kind == "quick" and (not e.clear or mode == "remove_tag" and e.in_group):
                continue
            if e.kind == "overlap" and mode != "include_separable":
                continue
            if e.kind == "group" and (
                (mode == "clear" and not e.clear) or (mode == "short" and e.span > SECOND)
            ):
                continue
            if mode == "thin" and e.start - last.get(e.birds, -5 * SECOND) < 5 * SECOND:
                continue
            if mode == "both_short" and e.span > SECOND:
                continue
            last[e.birds] = e.start
            i, j = e.birds
            target = int(e.kind != "quick")
            n[day, i, target, j] += 1
            n[day, j, target, i] += 1
    return Contrast.from_counts(g, n)


def group_graph(g, files, all_spans=False, multiple="two"):
    """Count one participation per individual. No interactions to outside labels."""
    n = np.zeros((3, g.size, g.size))
    for marks in files.values():
        for m in marks:
            birds = participants(g, m)
            if not birds or not all_spans and m.end - m.start > SECOND:
                continue
            if multiple == "two" and len(birds) != 2:
                continue
            for i in birds:
                n[0, i, i] += 1
            weight = 2 / (len(birds) * (len(birds) - 1)) if multiple == "split" else 1
            for i, j in itertools.combinations(birds, 2):
                n[1, i, j] += weight
                n[1, j, i] += weight
    return n
