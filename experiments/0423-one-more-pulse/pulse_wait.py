"""A first pulse can be the end of the call or can have a continuation."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0421-twins")]
import sibling_match as sm  # isort: skip

from collections import defaultdict
from dataclasses import dataclass

import numpy as np

kt = sm.kt
LIMIT = 7000


def family_records():
    groups, _ = kt.load()
    return [g for g in groups if g.adult >= 0 and g.column > 0]


@dataclass(frozen=True)
class Opening:
    time: int
    length: int
    extra: int
    wait: int
    label: bool


def openings(session):
    calls = session.calls
    last = -1
    out = []
    kids = [c for c in calls if c.who != 2]
    i = 0
    for j, c in enumerate(calls):
        allowed = c.valid and c.who == 2 and c.start >= last
        last = max(last, c.end)
        if not allowed or c.first % 2_400_000 + LIMIT > 1_800_000:
            continue
        if j + 1 < len(calls) and calls[j + 1].start < c.first:
            continue
        while i < len(kids) and kids[i].start < c.first:
            i += 1
        delay = LIMIT + 1
        if i < len(kids):
            following = kids[i]
            if not following.valid and following.start <= c.first + LIMIT:
                continue
            delay = following.start - c.first
        extra = c.end - c.first
        if extra + 1500 > LIMIT and c.end % 2_400_000 + 1500 > 1_800_000:
            continue
        assert extra >= 0
        out.append(Opening(c.first, c.first - c.start, extra, delay, c.label))
    return out


def pairs(rows, tolerance=100, unique=False, tag=False):
    a = [v for v in rows if v.extra == 0 and (v.label or not tag)]
    for v in rows:
        if v.extra == 0 or (tag and not v.label):
            continue
        candidates = [
            x for x in a if abs(x.time - v.time) <= 300_000 and abs(x.length - v.length) <= tolerance
        ]
        if not candidates:
            continue
        ctrl = min(candidates, key=lambda x: (abs(x.time - v.time), abs(x.length - v.length), x.time))
        if unique:
            a.remove(ctrl)
        yield v, ctrl


def outputs(rows):
    t = np.array([x.wait for x in rows])
    e = np.array([x.extra for x in rows])
    return np.column_stack(
        [
            t <= 200,
            t <= 1500,
            t <= 3000,
            t <= 5000,
            t <= 7000,
            np.minimum(t, LIMIT),
            (t >= e) & (t <= e + 1500),
            t < e,
            t <= e + 1500,
            [x.length for x in rows],
            e,
        ]
    ).mean(0)


def summarize(records, late=False, **kwargs):
    units = defaultdict(list)
    sessions = 0
    n = 0
    unique = 0
    dtime = []
    dlen = []
    for session, events in records:
        if late and session.column < 5:
            continue
        matched = list(pairs(events, **kwargs))
        if not matched:
            continue
        sessions += 1
        n += len(matched)
        unique += len({b.time for _, b in matched})
        dtime.extend([abs(a.time - b.time) for a, b in matched])
        dlen.extend([abs(a.length - b.length) for a, b in matched])
        units[session.family, session.children[0]].extend(matched)
    assert len(units) == 10
    blocks = [np.stack([outputs(v) for v in zip(*units[k])]) for k in sorted(units)]
    cohorts = np.array(blocks).reshape(5, 2, 2, -1).mean(1)
    contrasts = cohorts[:, 0] - cohorts[:, 1]
    c, d = cohorts.mean(0)
    stats = {}
    for i, key in enumerate(
        (
            "early",
            "primary",
            "three",
            "five",
            "seven",
            "mean_ms",
            "final_only",
            "during",
            "by_final",
            "length",
            "extra",
        )
    ):
        w = contrasts[:, i]
        stats[key] = {
            "single": float(d[i]),
            "double": float(c[i]),
            "change": float(w.mean()),
            "cohorts": w.tolist(),
        }
    return {
        "pairs": n,
        "unique_controls": unique,
        "sessions": sessions,
        "per_young": [len(units[k]) for k in sorted(units)],
        "median_separation_s": float(np.median(dtime) / 1000),
        "median_length_difference_ms": float(np.median(dlen)),
        "outcomes": stats,
        "p": sm.exact(0.5 - contrasts[:, 1]),
    }
