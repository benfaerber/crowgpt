"""Apply the fixed reply rule to all possible pairs in a group."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0410-time-to-evidence")]
import excess_time as et  # isort: skip

sys.path[:0] = [str(HERE.parent / d) for d in ("0340-social-timing", "0395-separate-pairs")]
import rooks  # isort: skip
import segments as seg  # isort: skip

from itertools import combinations

import numpy as np


def dyad(names, files):
    side = {n: i for i, n in enumerate(names)}
    a = np.array(
        [
            (m.start, side[m.name], k)
            for k, marks in enumerate(files.values())
            for m in marks
            if m.call and m.name in side
        ],
        np.int64,
    )
    if not len(a):
        return [et.strength([], []) for _ in range(2)]
    return et.detail(*a.T.copy())


def ranks(group, matrix):
    # Any member of a focal bird's triad counts, one nomination per focal.
    first = 0.0
    for i, partners in group.partners.items():
        row = matrix[i].astype(float)
        row[i] = -np.inf
        winners = np.flatnonzero(row == row.max())
        first += sum(j in partners for j in winners) / len(winners)
    return {
        "first": float(first),
        "against_same_sex": float(rooks.score(group, matrix)),
    }


def hit(group, i, j):
    return j in group.partners.get(i, ())


def confusion(rows):
    out = {}
    for m, label in enumerate(["other", "partner"]):
        r = [x for x in rows if x["partner"] == m]
        counts = [sum(x["flags"] == i for x in r) for i in range(3)]
        out[label] = {
            "total": len(r),
            "both_testable": sum(bool(x["testable"]) for x in r),
            "both": counts[2],
            "one": counts[1],
            "none": counts[0],
        }
    a, b = out["partner"], out["other"]
    out["precision"] = a["both"] / (a["both"] + b["both"]) if a["both"] + b["both"] else None
    out["recall"] = a["both"] / a["total"] if a["total"] else None
    return out


def audit(group, files):
    totals = rooks.by_day(group, files).sum(0)
    mat = rooks.features(totals)[0]
    rows = []
    scores = {k: np.full_like(mat, -1e9) for k in ["excess", "lower"]}
    for i, j in combinations(range(group.size), 2):
        z = dyad([group.names[i], group.names[j]], files)
        for k, a in scores.items():
            if all(r[k] is not None for r in z):
                a[i, j] = a[j, i] = min(r[k] for r in z)
        rows.append(
            {
                "pair": [i, j],
                "partner": hit(group, i, j),
                "flags": sum(q["positive"] for q in z),
                "testable": all(q["lower"] is not None for q in z),
                **{name: [v[name] for v in z] for name in ("n", "blocks", "excess", "lower")},
            }
        )
    return {
        "partnered": len(group.partners),
        "starts": int(totals[0].trace()),
        "flags": confusion(rows),
        "rank": {k: ranks(group, x) for k, x in {"close": mat, **scores}.items()},
        "links": rows,
    }


def flocks():
    g, files = seg.bt.finch()
    yield "finch", g, files
    yield "early", g, {"1": files["1"]}
    yield "later", g, {k: y for k, y in files.items() if k != "1"}
    files, groups = rooks.load()
    for k, y in zip("AB", (2020, 2022)):
        yield k, groups[y], files[y]
