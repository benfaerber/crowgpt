"""Timing, exposure and speaker controls for the three-choice playback task."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0453-which-two-are-mates")]
import paired_bonds as pb  # isort: skip

ps = pb.ps
from collections import defaultdict
from itertools import product

import numpy as np


def blocks(series, sex):
    cells = defaultdict(dict)
    for s in series:
        if s.sex != sex:
            continue
        k = (s.listener, s.day, s.kind)
        assert s.relation not in cells[k]
        cells[k][s.relation] = s
    out = []
    for v in cells.values():
        if len(v) < 3:
            continue
        row = tuple(v[k] for k in ps.RELATIONS)
        assert sorted(s.position for s in row) == [1, 2, 3]
        out.append(row)
    return out


def count(s, lo=100, hi=500, when="full"):
    v = s.times[when]
    return int(((v >= lo * 1000) & (v <= hi * 1000)).sum())


def total(s):
    return len(s.times["full"])


def values(b, fn):
    return np.array([[float(fn(s)) for s in row] for row in b])


def ids(b):
    return np.array([r[0].listener for r in b]), np.array([r[0].day for r in b])


def residual(b, x):
    listener, _ = ids(b)
    position = values(b, lambda s: s.position).astype(int) - 1
    diff = x - x.mean(1, keepdims=True)
    out = np.zeros_like(x, dtype=float)
    for i in np.unique(listener):
        train = listener != i
        beta = np.array([diff[train][position[train] == k].mean() for k in range(3)])
        out[~train] = x[~train] - beta[position[~train]]
    return out


def daily(b, x):
    listener, day = ids(b)
    ranks = np.array([pb.rank(r) for r in x])
    scores = np.full((6, 2, 3), np.nan)
    for i in range(6):
        for t in range(2):
            z = ranks[(listener == i) & (day == t + 1)]
            if len(z):
                scores[i, t] = z.mean(0)
    assert np.isfinite(scores).all()
    out = np.stack([[pb.winners(r) for r in bird] for bird in scores])
    return out, scores


def describe(p, r):
    return {
        "hits": p.sum((0, 1)).tolist(),
        "outright": (p == 1).sum((0, 1)).tolist(),
        "mean_ranks": r.mean((0, 1)).tolist(),
        "mate_both": float(np.prod(p[:, :, 0], axis=1).sum()),
        "first": float(p[:, 0, 0].sum()),
        "second": float(p[:, 1, 0].sum()),
    }


def match_order(b, scores):
    """Compare mate to a competitor whose position relative to the mate switched."""
    cells = defaultdict(dict)
    for r, z in zip(b, scores, strict=True):
        for j in (1, 2):
            a, c = r[0], r[j]
            delta = float(z[0] - z[j])
            cells[a.listener, a.kind, c.speaker, c.relation][a.day] = (
                int(a.position < c.position),
                delta,
            )
    diffs = []
    for day in cells.values():
        if len(day) == 2 and day[1][0] != day[2][0]:
            u, v = sorted(day.values(), reverse=True)
            diffs.append([u[1], v[1]])
    a = np.asarray(diffs)
    if not len(a):
        return {"matched": 0}
    w = (a > 0) + 0.5 * (a == 0)
    both = a.mean(1)
    return {
        "matched": len(a),
        "wins": (a > 0).sum(0).tolist(),
        "ties": (a == 0).sum(0).tolist(),
        "early_late": a.mean(0).tolist(),
        "beats": w.mean(0).tolist(),
        "both_won": int(np.all(w == 1, axis=1).sum()),
        "avg_won": float(np.mean((both > 0) + 0.5 * (both == 0))),
    }


def exact_set(b, x):
    same = defaultdict(list)
    for row, u in zip(b, x, strict=True):
        for s, q in zip(row, u, strict=True):
            other = (u.sum() - q) / 2
            same[s.files, s.day].append((s.relation == "mate", s.speaker, float(q), float(q - other)))
    scores = defaultdict(list)
    comparisons = 0
    for trials in same.values():
        a = [r for r in trials if r[0]]
        alt = [r for r in trials if not r[0]]
        assert len(a) <= 1
        if not a or not alt:
            continue
        diff = np.array(a[0][2:]) - np.array([v[2:] for v in alt])
        scores[a[0][1]].append(np.mean((diff > 0) + 0.5 * (diff == 0), axis=0))
        comparisons += len(alt)
    m = np.mean([np.mean(u, axis=0) for u in scores.values()], axis=0)
    return {
        "speakers": len(scores),
        "sets_by_day": sum(map(len, scores.values())),
        "alternatives": comparisons,
        "raw": float(m[0]),
        "relative": float(m[1]),
    }


def per_sex(b, sex):
    x = values(b, count)
    p = values(b, lambda s: s.position)
    n = values(b, total)
    late = values(b, lambda s: count(s, 1100, 1500))
    share = np.divide(x, n, out=np.zeros_like(x), where=n > 0)
    share[(n == 0).any(1)] = 0
    methods = {
        "early": x,
        "total": n,
        "late": late,
        "contrast": x - late,
        "share": share,
        "adjust": residual(b, x),
        "adjust_contrast": residual(b, x - late),
        "first30": values(b, lambda s: count(s, when="first")),
        "last30": values(b, lambda s: count(s, when="last")),
        "prefer_early": -p,
        "prefer_late": p,
        **{f"position_{k}": (p == k).astype(float) for k in range(1, 4)},
    }
    out = {k: describe(*daily(b, z)) for k, z in methods.items()}
    out["by_position"] = [
        {
            "n": (p == k).sum(0).tolist(),
            "early_mean": float(x[p == k].mean()),
            "total_mean": float(n[p == k].mean()),
        }
        for k in range(1, 4)
    ]
    out["complete"] = int(np.all(n > 0, axis=1).sum())
    out["mean_order"] = p.mean(0).tolist()
    out["mean_count"] = x.mean(0).tolist()
    out["switch"] = match_order(b, x)
    out["identical"] = exact_set(b, x)
    out["by_type"] = {}
    for kind in ps.TYPES[sex]:
        take = np.array([v[0].kind == kind for v in b])
        z = np.array([pb.winners(pb.rank(v)) for v in x[take]])
        out["by_type"][kind] = {
            "choices": len(z),
            "alone": float(z[:, 0].mean()),
            "omitted": describe(*daily([v for v in b if v[0].kind != kind], x[~take])),
        }
    out["grid"] = {}
    for start in range(0, 301, 50):
        for end in range(350, 801, 50):
            a = values(b, lambda s, a=start, z=end: count(s, a, z))
            out["grid"][f"{start}-{end}"] = describe(*daily(b, a))["hits"][0]
    return out


def allowed(b):
    """Keep the exact within-block order pattern of a mate for a couple."""
    ok = np.ones((6, 3), bool)
    for r in b:
        ok[r[0].listener] &= [s.position == r[0].position for s in r]
    return ok


def reference(options, selected):
    """One designation per relationship chosen for both days and both sexes of a couple."""
    choices = np.array(list(product(*[np.flatnonzero(r) for r in options])))
    scores = selected[np.arange(6), choices].sum(1)
    ge = int((scores >= scores[0] - 1e-9).sum())
    return {"n": len(scores), "hits": float(scores[0]), "at_least": ge, "p": ge / len(scores)}


def selection_check(series):
    """How often would a label reassignment match the observed result anywhere in the scanned windows?"""
    sex_scores = []
    for sex in ps.TYPES:
        b = blocks(series, sex)
        vals = []
        for start in range(0, 301, 50):
            for end in range(350, 801, 50):
                v = values(b, lambda s, a=start, z=end: count(s, a, z))
                p, _ = daily(b, v)
                vals.append(p.sum(1))
        sex_scores.append(vals)
    u = np.sum(sex_scores, axis=0)
    out = {}
    for label, n in (("roles", 3), ("familiar", 2)):
        choices = np.array(list(product(range(n), repeat=6)))
        hits = u[:, np.arange(6), choices].sum(-1)
        best = hits.max(0)
        out[label] = {
            "assignments": len(best),
            "at_least_17": int((best >= 17 - 1.0e-9).sum()),
            "as_high_as_best": int((best >= best[0] - 1.0e-9).sum()),
        }
    return out


def run(series):
    score = []
    ok = []
    out = {}
    for sex in ps.TYPES:
        b = blocks(series, sex)
        z = per_sex(b, sex)
        chosen, _ = daily(b, values(b, count))
        score.append(chosen.sum(1))
        ok.append(allowed(b))
        out[sex] = z
    total = np.sum(score, axis=0)
    out["selection"] = selection_check(series)
    out["roles"] = reference(np.ones((6, 3), bool), total)
    out["familiar"] = reference(np.ones((6, 2), bool), total[:, :2])
    out["same_positions"] = reference(np.all(ok, axis=0), total)
    combined = [sum(out[sex]["grid"][key] for sex in ps.TYPES) for key in out["female"]["grid"]]
    out["grid"] = {
        "n": len(combined),
        "min": min(combined),
        "max": max(combined),
        "median": float(np.median(combined)),
        "as_high": int((np.array(combined) >= total[:, 0].sum() - 1.0e-9).sum()),
    }
    return out
