"""Compare controls at the same call phase, respecting repeated calls and cohorts."""

from bisect import bisect_left
from collections import Counter, defaultdict
from itertools import product

import numpy as np
import selection as se

SPECS = {
    "main": {},
    "tight": {"tolerance": 150},
    "wide": {"tolerance": 600},
    "nearest": {"nearest": True},
    "unique": {"unique": True},
    "young_past": {"match_y": True},
    "adult_past": {"match_a": True},
    "both_past": {"match_y": True, "match_a": True},
    "half_second": {"late": True},
    "single": {"pulses": 1},
    "double": {"pulses": 2},
    "older": {"older": True},
    "until": {"until": True},
    "by_start": {"from_start": True},
}
COLUMNS = (
    "ten",
    "five",
    "second",
    "fifteen",
    "parent_ten",
    "parent_five",
    "parent_second",
    "parent_fifteen",
    "adult_pre30",
    "young_pre30",
    "young_pre3",
    "adult_length_ms",
    "start_rel_ms",
    "finish_rel_ms",
    "control_interrupted",
)


def outcomes(case, c, adult_starts, clock=False):
    t, e = se.placed(case, c, clock)

    def starts(x, y):
        if y > se.SESSION:
            return np.nan
        return int(bisect_left(adult_starts, x) < bisect_left(adult_starts, y))

    def windows(x):
        return [
            starts(x, x + 10_000),
            starts(x, x + 5000),
            starts(x + 5000, x + 10_000),
            starts(x, x + 15_000),
        ]

    return np.array(
        [
            *windows(e),
            *windows(c.end),
            c.recent,
            c.young_recent,
            c.young_gap < 3000,
            c.duration,
            t - c.end,
            e - c.end,
            c.onset is not None,
        ],
        float,
    )


def equal_variants(x):
    """Release aggregates only. Each eligible control gets 1/n within case."""
    per_child = []
    for group in x:
        pair = np.array(group)
        if len(pair) > 0:
            per_child.append(pair.mean(0))
    return np.mean(per_child, axis=0) if per_child else None


def flip(d):
    scores = np.array(list(product([-1, 1], repeat=len(d)))) @ d
    return float(np.mean(scores <= d.sum() + 1e-12))


def aggregate(tab, j):
    cohorts = []
    total = 0
    for f in range(5):
        per_child = []
        for k in range(2):
            vals = []
            for actual, ctrl in tab[f, k]:
                y = ctrl[:, j]
                if np.isfinite(actual[j]) and np.any(np.isfinite(y)):
                    vals.append([actual[j], np.nanmean(y)])
            total += len(vals)
            per_child.append(vals)
        cohorts.append(equal_variants(per_child))
    keep = np.array([c for c in cohorts if c is not None])
    if not len(keep):
        return {"cases": 0}
    net = keep[:, 0] - keep[:, 1]
    a, b = keep.mean(0)
    return {
        "cases": total,
        "actual": float(a),
        "control": float(b),
        "delta": float(a - b),
        "cohort_differences": [float(c[0] - c[1]) if c is not None else None for c in cohorts],
        "p_lower": flip(net) if j == 0 else None,
    }


def summary(records, older=False, **opts):
    table = defaultdict(list)
    totals = Counter(sessions=0, available=0, matched=0, candidates=0, distinct=0)
    lengths = []
    dts = []
    costs = []
    for session, calls, adult_starts in records:
        if older and session.column < 5:
            continue
        used = set()
        for case, controls in se.matches(calls, **opts):
            totals["available"] += 1
            if not controls:
                continue
            totals["matched"] += 1
            totals["candidates"] += len(controls)
            lengths.append(len(controls))
            dts.extend([abs(c.start - case.start) / 1000 for c in controls])
            costs.extend([abs(c.duration - case.duration) for c in controls])
            used.update(c.start for c in controls)
            obs, *cf = [
                outcomes(case, c, adult_starts, opts.get("from_start", False)) for c in [case, *controls]
            ]
            table[session.family, session.children[0]].append((obs, np.array(cf)))
        totals["sessions"] += int(bool(used))
        totals["distinct"] += len(used)
    sizes = [len(table[f, k]) for f in range(5) for k in range(2)]
    assert sum(sizes) == totals["matched"]
    return {
        **totals,
        "per_youngster": sizes,
        "controls_median": float(np.median(lengths)),
        "median_duration_mismatch_ms": float(np.median(costs)),
        "median_distance_s": float(np.median(dts)),
        "results": {k: aggregate(table, i) for i, k in enumerate(COLUMNS)},
    }
