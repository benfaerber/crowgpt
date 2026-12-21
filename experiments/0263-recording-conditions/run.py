"""Pair capture codes within a group without assigning them an undocumented meaning."""

from collections import Counter
from itertools import combinations

import numpy as np
from metadata import HERE, by, codes, date_key, save, trains
from scipy.optimize import linear_sum_assignment

LABELS = ["bf", "af", "sc", "pf", "plasticcrow", "familiarfred", "predator", "dove"]
FIELDS = ["n", "call_ms", "ioi_ms", "gap_ms", "change_ms", "multiple", "other_callers"]


def average(a):
    a = np.asarray(a)
    if not len(a):
        return None
    a = a[np.isfinite(a)]
    return np.mean(a) if len(a) else None


def recording(g, meta, mode="clean"):
    z = []
    for (f, b), v in by(g, "file", "bird").items():
        m = meta[f]
        day = date_key(m, mode)
        if day is None or m["code"] not in LABELS or len(by(v, "group", "size")) > 1:
            continue
        peers = len(by([r for r in g if r["file"] == f], "bird")) - 1
        m2 = [r for r in v if r["n"] >= 2]
        m3 = [r for r in v if r["n"] >= 3]
        z.append(
            {
                "file": f,
                "bird": b,
                "location": m["location"],
                "code": m["code"],
                "day": day,
                "group": v[0]["group"],
                "size": v[0]["size"],
                "n": np.mean([r["n"] for r in v]),
                "call_ms": 1000 * np.mean([r["duration"].mean() for r in v]),
                "ioi_ms": average([1000 * r["ioi"].mean() for r in m2]),
                "gap_ms": average([1000 * r["gap"].mean() for r in m2]),
                "change_ms": average([1000 * (r["ioi"][-1] - r["ioi"][0]) for r in m3]),
                "multiple": len(m2) / len(v),
                "other_callers": peers,
            }
        )
    return z


def collapse(x, tag):
    result = []
    for day, v in sorted(by([r for r in x if r["code"] == tag], "day").items()):
        result.append(
            {"day": day}
            | {k: average([r[k] for r in v if r[k] is not None]) for k in FIELDS}
        )
    return result


def matches(x, a, b, limit):
    rows = []
    for (bird, group, location, size), v in by(
        x, "bird", "group", "location", "size"
    ).items():
        s, t = collapse(v, a), collapse(v, b)
        if not s or not t:
            continue
        cost = np.abs(np.subtract.outer([r["day"] for r in s], [r["day"] for r in t]))
        i, j = linear_sum_assignment(np.where(cost <= limit, cost, 100000))
        for l, r in zip(i, j, strict=True):
            if cost[l, r] > limit:
                continue
            u, w = s[l], t[r]
            rows.append(
                {
                    "bird": bird,
                    "group": group,
                    "loc": location,
                    "size": size,
                    "delay": w["day"] - u["day"],
                    "first": u["day"],
                    "second": w["day"],
                    **{
                        k: w[k] - u[k]
                        if w[k] is not None and u[k] is not None
                        else None
                        for k in FIELDS
                    },
                }
            )
    return rows


def describe(z):
    result = {
        "pairs": len(z),
        "birds": len(by(z, "bird")),
        "groups": len(by(z, "group")),
        "first_days": len(by(z, "first")),
        "second_days": len(by(z, "second")),
        "mean_days_between": average([abs(r["delay"]) for r in z]),
        "second_later": sum(r["delay"] > 0 for r in z),
    }
    if len(z) < 2:
        return result
    for k in FIELDS:
        y = [r for r in z if r[k] is not None]
        if not y:
            continue
        v = [average([r[k] for r in group]) for group in by(y, "bird").values()]
        result[k] = {
            "pairs": len(y),
            "birds": len(v),
            "mean": np.mean(v),
            "positive": sum(r > 0 for r in v),
            "by_first_day": np.mean(
                [np.mean([r[k] for r in g]) for g in by(y, "first").values()]
            ),
            "by_second_day": np.mean(
                [np.mean([r[k] for r in g]) for g in by(y, "second").values()]
            ),
        }
    return result


def main():
    m = codes()
    g = trains(population="spain")
    x = recording(g, m)
    coverage = {}
    for a in LABELS:
        f = {
            k: v for k, v in m.items() if v["code"] == a and v["status"] == "agreement"
        }
        h = [r for r in g if r["file"] in f]
        coverage[a] = {
            "files": len(f),
            "dates": len(by(h, "date")),
            "birds": len(by(h, "bird")),
            "groups": len(by(h, "group")),
            "sequences": len(h),
            "calls": sum(r["n"] for r in h),
            "joint_dates": sum(
                len(by(v, "location")) > 1 for v in by(list(f.values()), "day").values()
            ),
        }
    z = {
        "status": Counter(v["status"] for v in m.values()),
        "coverage": coverage,
        "same_day": {
            k: describe(matches(recording(g, m, k), "bf", "af", 0))
            for k in ("clean", "day", "embedded")
        },
        "near_dates": {
            f"{a}_{b}": describe(matches(x, a, b, 14))
            for a, b in combinations(LABELS, 2)
        },
        "bf_af_week": describe(matches(x, "bf", "af", 7)),
        "bf_af_month": describe(matches(x, "bf", "af", 30)),
    }
    print(z["status"], z["same_day"]["clean"], z["near_dates"]["bf_af"])
    save(HERE / "results.json", z)


if __name__ == "__main__":
    main()
