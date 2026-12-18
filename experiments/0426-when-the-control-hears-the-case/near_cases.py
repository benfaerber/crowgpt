"""Try the nearby-control rule with the true case and each fake case in turn."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0425-same-point-in-the-call")]
import comparison as comp  # isort: skip

se = comp.se
Run = se.Run

from bisect import bisect_left
from collections import defaultdict
from dataclasses import replace

import numpy as np

LABELS = (
    "focus",
    "all",
    "nearest",
    "early",
    "contains",
    "sole",
    "omit",
    "all_diff",
    "near_diff",
    "near_minus_all",
    "omit_diff",
)
OPTIONS = {
    "main": {},
    "far": {"guard": 20000},
    "single": {"pulses": 1},
    "double": {"pulses": 2},
    "history": {"past": True},
    "history_far": {"past": True, "guard": 20000},
    "balanced": {"balanced": True},
    "balanced_far": {"balanced": True, "guard": 20000},
}


def returned(anchor, target, starts, check=False):
    t = target.end + anchor.finish - anchor.end
    n = bisect_left(starts, t + 10000) - bisect_left(starts, t)
    contains = int(t <= anchor.start < t + 10000)
    if check:
        assert n == sum(t <= a < t + 10000 for a in starts)
    return (
        int(n > 0),
        int(target.start < anchor.start),
        contains,
        int(n == 1 and contains),
        int(n > contains),
    )


def analyze(case, controls, starts, guard=0, balanced=False, check=False):
    pool = [x for x in controls if abs(x.start - case.start) >= guard]
    if not pool:
        return None
    previous = [v for v in pool if v.start < case.start]
    later = [v for v in pool if v.start > case.start]
    if balanced and not (previous and later):
        return None
    closest = (
        [max(previous, key=lambda x: x.start), min(later, key=lambda x: x.start)]
        if balanced
        else [
            min(
                pool, key=lambda a: (abs(a.start - case.start), abs(a.duration - case.duration), a.start)
            )
        ]
    )
    hit = returned(case, case, starts, check)[0]
    all_rate = sum(returned(case, c, starts, check)[0] for c in pool) / len(pool)
    ne = np.mean([returned(case, c, starts) for c in closest], axis=0)
    return np.array([hit, all_rate, *ne, hit - all_rate, hit - ne[0], all_rate - ne[0], hit - ne[4]])


def artificial(case, c, available, past=False):
    t, e = se.placed(case, c)
    faux = replace(c, onset=t, finish=e)
    if not faux.case:
        return None
    # No other true interruptions can serve as controls.
    _, matches = next(
        se.matches([faux, *[v for v in available if v is not c]], match_y=past, match_a=past)
    )
    return faux, matches


def all_rows(records, stage):
    rows = defaultdict(list)
    for idx, (s, calls, starts) in enumerate(records):
        quiet = [c for c in calls if c.onset is None]
        for past in (False, True):
            for case, pool in se.matches(calls, match_a=past, match_y=past):
                if not pool:
                    continue
                fake = [q for c in pool if (q := artificial(case, c, quiet, past)) is not None]
                for k, v in OPTIONS.items():
                    if v.get("past", False) != past or (v.get("pulses", case.pulses) != case.pulses):
                        continue
                    settings = {key: val for key, val in v.items() if key in ("guard", "balanced")}
                    true = analyze(case, pool, starts, check=k == "main", **settings)
                    if true is None:
                        continue
                    values = [
                        z for f, ctrl in fake if (z := analyze(f, ctrl, starts, **settings)) is not None
                    ]
                    rows[k].append((s.family, s.children[0], true, values))
        if idx % 10 == 0 or idx + 1 == len(records):
            stage.update(idx + 1, len(records))
    return rows


def summarize(data, mode):
    by_kid = defaultdict(list)
    total = cases = 0
    for f, t, obs, choices in data:
        if mode != "all" and not choices:
            continue
        by_kid[f, t].append(np.mean(choices, axis=0) if mode == "pseudo" else obs)
        total += len(choices)
        cases += 1
    cohorts = []
    sizes = []
    for f in range(5):
        pair = [by_kid[f, t] for t in range(2)]
        sizes.extend(map(len, pair))
        cohorts.append(comp.equal_variants(pair))
    means = np.array([b for b in cohorts if b is not None]).mean(0)
    return {
        "cases": cases,
        "eligible_fakes": total,
        "counts": sizes,
        **dict(zip(LABELS, means.tolist())),
        "cohorts": {
            k: [float(b[LABELS.index(k)]) if b is not None else None for b in cohorts]
            for k in ("all_diff", "near_diff", "near_minus_all")
        },
    }
