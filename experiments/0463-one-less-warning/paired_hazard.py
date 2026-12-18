"""How much of a warning is associated with what came before it?"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0460-before-the-alarm")]
import seet_score as ss  # isort: skip
import numpy as np

st = ss.st

from itertools import product

from scipy.stats import hypergeom


def binary_joint(m):
    """Column order two/control, two/seet, one/control, one/seet."""
    n = len(m)
    a, b = m[:, 1], m[:, 2]
    observed = int(a @ b)
    return {
        "n": n,
        "totals": m.sum(0).tolist(),
        "shared": observed,
        "expected": float(a.sum() * b.sum() / n),
        "overlap_tail": float(hypergeom.sf(observed - 1, n, int(a.sum()), int(b.sum()))),
        "disagreements": int((a != b).sum()),
        "cells": {
            "".join(map(str, row)): int((m == row).all(1).sum()) for row in product(range(2), repeat=4)
        },
    }


def wide(data):
    left = {a.bird: (a, b) for a, b in data[2]}
    right = {a.bird: (a, b) for a, b in data[3]}
    return [(*left[k], *right[k]) for k in sorted(left.keys() & right.keys())]


def measure(rows, key):
    if not rows:
        return {"n": 0}

    def get(x):
        if key == "field_flee":
            return int(x.raw.lower().startswith("flee"))
        if key == "field_cover":
            return int("to cover" in x.raw and "not to cover" not in x.raw)
        return getattr(x, key)

    m = np.array([[get(q) for q in trial] for trial in rows])
    t, s, u, v = m.T
    g = [q[0].territory for q in rows]
    out = {
        "n": len(rows),
        "totals": m.sum(0).tolist(),
        "means": m.mean(0).tolist(),
        "middle": st.signed(s - u, g),
        "two": st.signed(t - s, g),
        "one": st.signed(u - v, g),
        "extra": st.signed(t - s - u + v, g),
        "difference": float((t - s - u + v).mean()),
    }
    if key == "reaction":
        out["middle_table"] = [[int(((s == i) & (u == j)).sum()) for j in range(6)] for i in range(6)]
    else:
        out["joint"] = binary_joint(m)
    return out


def full(data):
    result = {}
    for key in ("flee", "cover", "reaction"):
        v = [[getattr(x, key) - getattr(y, key) for x, y in data[i]] for i in [2, 3]]
        result[key] = {
            "two": float(np.mean(v[0])),
            "one": float(np.mean(v[1])),
            "difference": float(np.mean(v[0]) - np.mean(v[1])),
        }
        a, b = [
            [(x, y) for x, y in data[i] if x.bird not in {q.bird for q, r in data[5 - i]}]
            for i in [2, 3]
        ]
        new = [[getattr(x, key) - getattr(y, key) for x, y in z] for z in (a, b)]
        result[key]["nonoverlap"] = {
            "n": [len(t) for t in new],
            "two": float(np.mean(new[0])),
            "one": float(np.mean(new[1])),
            "difference": float(np.mean(new[0]) - np.mean(new[1])),
        }
    return result


def time_checks(data):
    raw = st.sheets()[1]
    lat = {(q["C"].lower(), int(q["G"] == "seet")): st.ms(q["N"]) for q in raw}
    rows = [x for pair in data[2] for x in pair]
    g = np.array([x.territory for x in rows])
    scan = np.array([x.scan for x in rows])
    t = np.array([lat[x.bird, x.seet] or 99999 for x in rows])
    assert (t < 99999).sum() == 36 and all((u < 99999) == x.flee for x, u in zip(rows, t, strict=True))
    context = np.array([[x.seet, x.order] for x in rows])
    out = {}
    for label, low, high in (
        ("fast", 0, 140),
        ("later", 170, 310),
        ("by500", 0, 500),
        ("ever", 0, 99998),
    ):
        y = ((t >= low) & (t <= high)).astype(int)
        contrast = st.signed(y[::2] - y[1::2], g[::2])
        scores = {}
        for model, x in (("context", context), ("with_scan", np.column_stack([context, scan]))):
            p = np.full(len(t), np.nan)
            for h in np.unique(g):
                test = g == h
                p[test] = ss.classify(x[~test], y[~test], x[test])
            assert np.isfinite(p).all()
            scores[model] = float(np.mean((p - y) ** 2))
        out[label] = {
            "totals": y.reshape(-1, 2).sum(0).tolist(),
            "control_first": int(y[::2][context[::2, 1] == 1].sum()),
            "control_only": contrast,
            "brier": scores,
        }
    return out


def main():
    data, _ = st.read()
    rows = wide(data)
    assert len(rows) == 21

    def clean(a, b):
        return a.date_ok and b.date_ok and (a.day - b.day).days * (a.order - b.order) >= 0

    subs = {
        "all": rows,
        "clean": [t for t in rows if clean(*t[:2]) and clean(*t[2:])],
        "same_day": [t for t in rows if t[0].day == t[1].day and t[2].day == t[3].day],
        "same_order": [t for t in rows if t[0].order == t[2].order],
        "other_order": [t for t in rows if t[0].order != t[2].order],
        "same_young": [t for t in rows if t[0].young == t[2].young],
    }
    tests = {
        k: {x: measure(q, x) for x in ("flee", "cover", "reaction", "field_flee", "field_cover")}
        for k, q in subs.items()
    }
    out = {"paired": tests, "between": full(data), "timing": time_checks(data)}
    other = ss.same_birds(data[2], data[3])
    for name in ("flee", "cover", "reaction"):
        assert other[name]["more_in_urgent"] == tests["all"][name]["extra"]
    return out
