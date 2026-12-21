"""Read individual ordinal positions. BirdID has a different meaning in each table."""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0257-first-and-last-notes"))
from rhythm import by, describe, nested, pairset, study

# isort: split
from subjects import DATA, save

OUT = DATA / "experiments" / HERE.name

__all__ = [
    "HERE",
    "OUT",
    "by",
    "clock",
    "cohort",
    "describe",
    "nested",
    "pairset",
    "save",
    "sequences",
    "study",
    "widths",
]


def raw(tag):
    g = json.loads((OUT / (tag + ".json")).read_text())
    check = json.loads((OUT / "checks.json").read_text())[tag]
    assert (
        len(g) == check["rows"]
        and abs(sum(r["dur"] for r in g) - check["sum_seconds"]) < 1e-7
    )
    return g


def clock(v, mode="on"):
    w = np.array([r["dur"] for r in v])
    n = v[0]["n"]
    assert (
        n == len(v)
        and len(by(v, "n", "bird")) == 1
        and [r["position"] for r in v] == list(range(1, n + 1))
    )
    result = {"seq": v[0]["seq"], "bird": v[0]["bird"], "duration": w, "n": n}
    if "ms" not in v[0]:
        return result
    assert len(by(v, "file", "date", "collection")) == 1
    a = np.array([r["ms"] for r in v], dtype=np.int64)
    assert np.all(np.diff(a) > 0)
    date = v[0]["date"]
    # Work in seconds within the day, to preserve millisecond differences.
    t = (a % 86400000) / 1000
    if mode == "off":
        t = t - w
    elif mode == "mid":
        t = t - 0.5 * w
    u = t + w
    return result | {
        "file": v[0]["file"],
        "group": v[0]["collection"],
        "date": date,
        "on": t,
        "off": u,
        "onset": t[0],
        "end": u[-1],
        "ioi": np.diff(t),
        "gap": t[1:] - u[:-1],
        "issues": [],
    }


def sequences(tag="wild", mode="on"):
    return [
        clock(sorted(v, key=lambda r: r["position"]), mode)
        for v in by(raw(tag), "seq").values()
    ]


def cohort(v, limit=1, tol=0.005):
    return [
        r
        for r in v
        if np.all(r["gap"] >= -tol - 1e-8) and np.all(r["gap"] <= limit + 1e-8)
    ]


def widths(g, lab=False):
    groups = by(g, "n")
    out = {}
    keys = ("bird",) if lab else ("bird", "file")
    for n, h in sorted(groups.items()):
        z = [r | {"x": r["duration"] * 1000} for r in h]
        a = nested(z, keys)
        units = np.stack([nested(v, keys[1:]) for v in by(z, "bird").values()])
        out[n] = {
            "sequences": len(h),
            "units": len(units),
            "mean_ms": a,
            "end_minus_first_ms": a[-1] - a[0],
            "longer_last": np.mean(units[:, -1] > units[:, 0] + 1e-8),
        }
        if lab:
            out[n]["by_bird_ms"] = [
                nested(v, ()) for _, v in sorted(by(z, "bird").items())
            ]
    return out
