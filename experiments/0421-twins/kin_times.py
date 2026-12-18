"""Split family records on recording boundaries and preserve questionable events as blockers."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0420-pairs-to-trios")]
import marmoset_times as mt  # isort: skip

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from itertools import pairwise

import numpy as np
from scipy.io import loadmat

SOURCE = mt.DIR / "family.mat"
DIGEST = "66bf8d4acb3c7255af94beb99016c66453cb74f3ae368be4841fa80b7449f4c4"


@dataclass(order=True, frozen=True)
class Event:
    start: int
    end: int
    who: int
    valid: bool = True
    first: int = 0
    label: bool = True


@dataclass(frozen=True)
class Session:
    family: int
    column: int
    adult: int
    children: tuple
    calls: tuple


def channel(entry, side, animal, audit):
    def field(suffix):
        return np.atleast_1d(getattr(entry, side + suffix)).astype(float)

    a, b, c, d, label = [field(k) for k in ("starts", "finish", "starts2", "finish2", "types")]
    assert len(set(map(len, (a, b, c, d, label)))) == 1
    assert np.array_equal(np.isnan(c), np.isnan(d)) and np.isfinite(a + b).all()
    second = np.isfinite(c)
    full = np.where(second, d, b)
    good = (b > a) & (~second | ((c >= b) & (d > c)))
    start, first, end = [np.rint(t * 1000).astype(np.int64) for t in (a, b, full)]
    assert np.all(start // 2_400_000 == end // 2_400_000)
    assert np.all((start >= 0) & (start < 2_400_000 * np.size(entry.DateNum)))
    assert np.all(start % 2_400_000 <= 1_800_000)
    counts = Counter(start)
    unique = np.array([counts[t] == 1 for t in start], bool)
    audit.update(
        {
            "starts": len(a),
            "malformed": int((~good).sum()),
            "duplicate_rows": int((~unique).sum()),
            "out_of_order_steps": int((np.diff(start) < 0).sum()),
            "unknown_type": int(np.isnan(label).sum()),
            "blocked": int((~(good & unique)).sum()),
            "two_pulse": int(second.sum()),
        }
    )
    return [
        Event(int(t), int(max(u, f, t)), animal, bool(valid), int(max(t, f)), bool(tag == 1))
        for t, u, f, valid, tag in zip(start, end, first, good & unique, label)
    ]


def load():
    assert sha256(SOURCE.read_bytes()).hexdigest() == DIGEST
    raw = loadmat(SOURCE, simplify_cells=True)
    records = {k: v for k, v in sorted(raw.items()) if k.endswith("_info")}
    assert len(records) == 5
    audit = Counter()
    sessions = []
    for family, rows in enumerate(records.values()):
        assert rows.shape == (5, 10)
        ids = []
        for row in rows:
            names = {tuple(map(int, x.Animals)) for x in row if hasattr(x, "Animals")}
            assert len(names) == 1
            ids.append(names.pop())
        kids = ids[-1]
        adults = ids[0][0], ids[2][0]
        assert len(set(adults + kids)) == 4
        assert ids[:-1] == [(p, k) for p in adults for k in kids]
        for r, row in enumerate(rows):
            for j, x in enumerate(row):
                if not hasattr(x, "Animals"):
                    assert np.size(x) == 0
                    continue
                audit["populated_cells"] += 1
                members = tuple(kids.index(a) if a in kids else 2 for a in ids[r])
                calls = sorted(channel(x, "A", members[0], audit) + channel(x, "B", members[1], audit))
                for index in range(np.size(x.DateNum)):
                    here = tuple(e for e in calls if e.start // 2_400_000 == index)
                    sessions.append(
                        Session(
                            family, j, r // 2 if r != 4 else -1, tuple(n for n in members if n < 2), here
                        )
                    )
    assert sum(len(s.calls) for s in sessions) == audit["starts"] == 79064
    assert len(sessions) == 412
    audit.update(
        {
            "sessions": len(sessions),
            "adult_sessions": sum(s.adult != -1 for s in sessions),
            "offspring_starts": sum(c.who < 2 for s in sessions for c in s.calls),
        }
    )
    return sessions, dict(audit)


def replies(s, limit=7000, first=False, tag=False):
    last = -1
    for i, (a, b) in enumerate(pairwise(s.calls)):
        end = a.first if first else a.end
        gap = b.start - end
        if (
            a.valid
            and b.valid
            and a.who != b.who
            and not (tag and not (a.label and b.label))
            and a.start >= last
            and 0 <= gap <= limit
            and (i + 2 == len(s.calls) or s.calls[i + 2].start != b.start)
        ):
            yield a.who, b.who, gap
        last = max(end, last)
