"""Compare the first youngster onsets at matched points in an adult's call cycle."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0425-same-point-in-the-call")]
import comparison as comp  # isort: skip

se = comp.se
Run = se.Run
from bisect import bisect_left, bisect_right
from dataclasses import dataclass

import numpy as np

kt = se.pw.kt
END = se.SESSION
INF = END + 100000


@dataclass(frozen=True)
class Risk:
    v: se.AdultCall
    next_adult: int
    young: int
    finish: int
    after: int
    valid: bool
    adult_tag: bool
    young_tag: bool

    @property
    def lag(self):
        return self.young - self.v.end

    def eligible(self):
        return (
            self.valid
            and self.young < self.next_adult
            and self.young >= 60000
            and self.finish <= 1730000
        )


def risk(session):
    if not session.calls:
        return [], []
    base = session.calls[0].start // se.SLOT * se.SLOT
    adults = [a for a in session.calls if a.who == 2]
    kids = [a for a in session.calls if a.who != 2]
    aa = [a.start - base for a in adults]
    bb = [a.start - base for a in kids]
    controls, starts = se.select(session)
    records = []
    for c in controls:
        j = bisect_right(aa, c.start)
        nxt = aa[j] if j < len(aa) else INF
        pos = bisect_right(bb, c.start)
        t = bb[pos] if pos < len(bb) else INF
        second = bb[pos + 1] if pos + 1 < len(bb) else INF
        valid = pos < len(bb) and kids[pos].valid
        finish = kids[pos].end - base if valid else INF
        assert (t if t < c.end else None) == c.onset
        records.append(
            Risk(c, nxt, t, finish, second, valid, adults[j - 1].label, valid and kids[pos].label)
        )
    return records, starts


COLUMNS = (
    "five",
    "ten",
    "before_next",
    "during",
    "from_onset",
    "ten_onset",
    "parent_ten",
    "second",
    "two_pulses",
    "prior_a",
    "prior_y",
    "recent_y",
    "adult_duration_ms",
    "lag_ms",
    "juvenile_duration_ms",
    "column",
    "tag",
    "starts_next",
)


def material(case, r):
    return r.v.end + case.lag, r.v.end + case.finish - case.v.end


def potential(case, items):
    for r in items:
        if r is case or not 20000 <= abs(r.v.start - case.v.start) <= 300000:
            continue
        if r.v.pulses != case.v.pulses or abs(r.v.duration - case.v.duration) > 300:
            continue
        t, e = material(case, r)
        if r.v.start < t < min(r.next_adult, r.young) and e <= END - 10000:
            yield r


def measures(case, r, starts, column):
    t, e = material(case, r)

    def first(begin):
        j = bisect_left(starts, begin)
        return starts[j] if j < len(starts) else INF

    u = first(t)
    f = first(e)
    young = r.after if case is r else r.young
    return [
        f < e + 5000,
        f < e + 10000,
        f < min(young, e + 5000),
        u < e,
        u < t + 5000,
        u < t + 10000,
        first(r.v.end) < r.v.end + 10000,
        first(e + 5000) < e + 10000,
        r.v.pulses == 2,
        r.v.recent,
        r.v.young_recent,
        r.v.young_gap < 3000,
        r.v.duration,
        t - r.v.end,
        e - t,
        column,
        case.young_tag,
        u < min(young, t + 10000),
    ]


@dataclass(frozen=True)
class Match:
    s: kt.Session
    case: Risk
    controls: tuple
    real: np.ndarray
    other: np.ndarray

    def indices(self, kind):
        x = self.case
        if (
            kind == "row_a"
            and self.s.adult != 0
            or kind == "row_b"
            and self.s.adult != 1
            or kind == "later"
            and self.s.column < 5
            or kind == "code_one"
            and not (x.adult_tag and x.young_tag)
        ):
            return None
        if kind == "history":
            return [j for j, c in enumerate(self.controls) if se.history(x.v) == se.history(c.v)]
        if kind == "extra":
            return [j for j, c in enumerate(self.controls) if c.young >= c.v.end + x.lag + 1000]
        if kind == "uninterrupted":
            return [j for j, c in enumerate(self.controls) if c.young >= c.v.end]
        if kind == "code_one":
            return [j for j, c in enumerate(self.controls) if c.adult_tag]
        return range(len(self.controls))


def rows(s):
    tracks, starts = risk(s)
    for x in tracks:
        if not x.eligible() or x.lag >= 5000:
            continue
        c = tuple(potential(x, tracks))
        obs = np.array(measures(x, x, starts, s.column), float)
        others = np.array([measures(x, r, starts, s.column) for r in c], float).reshape(-1, len(COLUMNS))
        yield Match(s, x, c, obs, others)
