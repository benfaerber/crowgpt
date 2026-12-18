"""Locate interruptions and put the same youngster timing into other adult calls."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0424-after-an-interruption")]
import interruptions as inter  # isort: skip

from bisect import bisect_left
from dataclasses import dataclass

pw = inter.pw
Run = inter.Run
__all__ = ["Run", "history", "matches", "placed", "pw", "select"]
SESSION = 1_800_000
SLOT = 2_400_000


@dataclass(frozen=True)
class AdultCall:
    start: int
    first: int
    end: int
    recent: int
    young_recent: int
    young_gap: int
    onset: int | None
    finish: int | None

    @property
    def duration(self):
        return self.end - self.start

    @property
    def pulses(self):
        return 1 + int(self.first < self.end)

    @property
    def case(self):
        return self.onset is not None and self.onset >= 60_000 and self.finish <= 1_730_000


def select(s):
    """Unique adult interval. Keep active or malformed events as blockers."""
    adults = [c for c in s.calls if c.who == 2]
    kids = [c for c in s.calls if c.who != 2]
    adult_starts = [c.start for c in adults if c.valid]
    kid_starts = [c.start for c in kids if c.valid]
    chosen = []
    for a in adults:
        if not a.valid or a.end % SLOT > SESSION - 10_000:
            continue
        # Two other starts at once would also make the duplicated mark invalid.
        if any(v is not a and v.start < a.end and max(v.end, v.start + 1) > a.start for v in adults):
            continue
        if any(
            k.start == a.start
            or k.start < a.start < k.end
            or (not k.valid and a.start < k.start < a.end)
            for k in kids
        ):
            continue
        within = next((k for k in kids if a.start < k.start < a.end), None)
        previous = max((k.end for k in kids if k.valid and k.end <= a.start), default=a.start - SESSION)
        counts = [
            bisect_left(src, a.start) - bisect_left(src, a.start - 30_000)
            for src in (adult_starts, kid_starts)
        ]
        chosen.append(
            AdultCall(
                a.start % SLOT,
                a.first % SLOT,
                a.end % SLOT,
                *counts,
                a.start - previous,
                within.start % SLOT if within else None,
                within.end % SLOT if within else None,
            )
        )
    return chosen, [a % SLOT for a in adult_starts]


def placed(case, candidate, from_start=False):
    delta = (candidate.start - case.start) if from_start else (candidate.end - case.end)
    return case.onset + delta, case.finish + delta


def history(a):
    return (int(a.young_gap >= 3000) + int(a.young_gap >= 10_000), min(2, a.recent))


def matches(
    calls,
    tolerance=300,
    nearest=False,
    unique=False,
    match_y=False,
    match_a=False,
    late=False,
    pulses=0,
    until=False,
    from_start=False,
):
    """Return all cases, including cases lacking support in their recording."""
    used = set()
    for event in calls:
        if (
            not event.case
            or (late and event.onset - event.start < 500)
            or (pulses and event.pulses != pulses)
        ):
            continue
        controls = []
        for c in calls:
            if c is event or c.start in used or c.pulses != event.pulses:
                continue
            if abs(c.start - event.start) > 300_000 or abs(c.duration - event.duration) > tolerance:
                continue
            time, off = placed(event, c, from_start)
            if not c.start < time < c.end or off > SESSION - 10_000:
                continue
            if c.onset is not None and (not until or c.onset <= time):
                continue
            if (match_y and history(c)[0] != history(event)[0]) or (
                match_a and history(c)[1] != history(event)[1]
            ):
                continue
            controls.append(c)
        if controls and (unique or nearest):
            controls = [
                min(
                    controls,
                    key=lambda a: (
                        abs(a.start - event.start),
                        abs(a.duration - event.duration),
                        a.start,
                    ),
                )
            ]
            if unique:
                used.add(controls[0].start)
        yield event, controls
