"""Use the two earlier listener profiles to assign two later recordings."""

from collections import defaultdict
from itertools import product

import kin_times as kt
import numpy as np


def pick(records, adults, period, reverse=False, **kwargs):
    gaps = [[], []]
    n = [[], []]
    for s in records:
        if s.adult not in adults or (period != "all" and (s.column < 5) != (period == "early")):
            continue
        for child in s.children:
            target = 2 if reverse else child
            n[child].append(sum(c.who == target and c.valid for c in s.calls))
        for caller, listener, lag in kt.replies(s, **kwargs):
            if reverse and listener == 2:
                gaps[caller].append(lag)
            elif not reverse and listener < 2:
                gaps[listener].append(lag)
    return [np.array(t, int) for t in gaps], [float(np.mean(a)) if a else None for a in n]


def credit(d):
    return (
        float((d > 1e-12) + 0.5 * (abs(d) <= 1e-12))
        if np.ndim(d) == 0
        else (d > 1e-12) + 0.5 * (abs(d) <= 1e-12)
    )


def decide(a, b):
    x = np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2)
    d = x[:, ::-1].trace() - x.trace()
    return float(d), credit(d)


def hist(seq, limit, smooth=0):
    counts = np.stack([np.histogram(v, bins=np.arange(0, limit + 1, 500))[0] for v in seq]) + smooth
    c = np.pad(counts, ((0, 0), (1, 1)), mode="symmetric")
    sm = c[:, :-2] + 2 * c[:, 1:-1] + c[:, 2:]
    return sm / sm.sum(axis=1, keepdims=True)


def match(train, test, limit):
    x, p = train
    y, q = test
    n = [len(v) for v in x + y]
    out = {"n": n, "scored": min(n[:2]) >= 20 and min(n[2:]) >= 10}
    if not out["scored"]:
        return out
    m, v = decide(np.sqrt(hist(x, limit)), np.sqrt(hist(y, limit)))
    _, med = decide(np.array([[np.median(t)] for t in x]), np.array([[np.median(t)] for t in y]))
    _, rate = decide(np.array(p)[:, None], np.array(q)[:, None])
    a, b = hist(x, limit, 0.5)
    responses = []
    for i, t in enumerate(y):
        j = np.minimum(len(a) - 1, t // 500)
        responses.append(float(credit((1 - 2 * i) * (a[j] - b[j])).mean()))
    out.update(profile=v, margin=m, median=med, rate=rate, one=float(np.mean(responses)))
    return out


def exact(scores):
    x = np.array(scores) - 0.5
    perms = np.array(list(product([-1, 1], repeat=len(x))))
    return float(((perms @ x) >= x.sum() - 1e-12).mean())


def analyze(sessions, mode="cross", limit=7000, **kwargs):
    by = defaultdict(list)
    for s in sessions:
        by[s.family].append(s)
    result = []
    for k, records in by.items():
        if mode == "sibling":
            settings = [((0, 1), "all", (-1,), "all")]
        else:
            settings = []
            for adult in (0, 1):
                earlier = "all" if mode == "pool" else "early"
                later = "all" if mode == "pool" else "late"
                settings.append(((adult,), earlier, (adult if mode == "same" else 1 - adult,), later))
        for i, (a, pa, b, pb) in enumerate(settings):
            x = pick(records, a, pa, reverse=mode == "reverse", limit=limit, **kwargs)
            y = pick(records, b, pb, reverse=mode == "reverse", limit=limit, **kwargs)
            result.append({"cohort": k, "direction": i, **match(x, y, limit)})
    eligible = [r for r in result if r["scored"]]
    units = sorted({r["cohort"] for r in eligible})
    out = {"trials": len(eligible), "cohorts": len(units), "rows": result}
    if not eligible:
        return out
    for label in ("profile", "rate", "median", "one"):
        x = [float(np.mean([r[label] for r in eligible if r["cohort"] == k])) for k in units]
        out[label] = {"score": float(np.mean(x)), "by_cohort": x, "p": exact(x)}
    return out
