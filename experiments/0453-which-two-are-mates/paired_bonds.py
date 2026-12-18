"""Which of two assignments makes the response to a partner earlier?"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0451-new-finches")]
import second_day as sd  # isort: skip
from collections import defaultdict
from itertools import combinations

import numpy as np

ps = sd.ps

METHODS = ("mean", "median", "early", "all_first", "reported")


def measure(s, method):
    v = s.times["full"]
    if method == "reported":
        return s.reported
    if method == "all_first":
        return float(len(v))
    if method == "early":
        return float(((v >= 100000) & (v <= 500000)).sum())
    if method not in ("median", "mean"):
        raise ValueError(method)
    if not len(v):
        return None
    return -float((np.median(v) if method == "median" else v.mean()) / 1000)


def correct(diff):
    if diff is None or abs(diff) <= 1.0e-9:
        return 0.5
    return float(diff > 0)


def mean(v):
    return float(np.mean(v)) if len(v) else None


def square(a, b, c, d, method):
    """Order is listener 1 with 1, listener 1 with 2, listener 2 with 1, listener 2 with 2."""
    x, y, z, w = [measure(s, method) for s in (a, b, c, d)]
    if any(q is None for q in (x, y, z, w)):
        return {"margin": None, "paired": 0.5, "by_listener": 0.5, "by_speaker": 0.5}
    return {
        "margin": (x + w - y - z) * 0.5,
        "paired": correct(x + w - y - z),
        "by_listener": (correct(x - y) + correct(w - z)) * 0.5,
        "by_speaker": (correct(x - z) + correct(w - y)) * 0.5,
    }


def groups(series, sex):
    known = {}
    for s in series:
        if s.sex != sex:
            continue
        key = (s.listener, s.speaker, s.day, s.kind)
        assert key not in known
        known[key] = s
    for i, j in combinations(range(6), 2):
        for day in (1, 2):
            for kind in ps.TYPES[sex]:
                k = [(listener, speaker, day, kind) for listener in (i, j) for speaker in (i, j)]
                if not all(z in known for z in k):
                    continue
                a, b, c, d = [known[z] for z in k]
                assert a.files == c.files and b.files == d.files and not set(a.files) & set(b.files)
                assert a.relation == d.relation == "mate" and b.relation == c.relation == "familiar"
                yield (i, j), day, kind, (a, b, c, d)


def blocks(series, sex):
    data = defaultdict(list)
    for pair, day, kind, rows in groups(series, sex):
        a, b, c, d = rows
        pos = a.position + d.position - b.position - c.position
        data[pair].append(
            {
                "day": day,
                "kind": kind,
                "order": [s.position for s in rows],
                "mate_position_sum_difference": pos,
                "n": [len(s.times["full"]) for s in rows],
                "mean_delay_ms": [-measure(s, "mean") if len(s.times["full"]) else None for s in rows],
                **{k: square(*rows, k) for k in METHODS},
            }
        )
    out = []
    for pair, items in data.items():
        day_scores = []
        for day in (1, 2):
            some = [r for r in items if r["day"] == day]
            day_scores.append({k: mean([r[k]["paired"] for r in some]) for k in METHODS})
        assert all(z["mean"] is not None for z in day_scores)
        omit = lambda s: s["mean"]["margin"] is None
        supported = [r for r in items if not omit(r)]
        avg = {k: mean([s[k] for s in day_scores]) for k in METHODS}
        out.append(
            {
                "pair": list(pair),
                "daily": day_scores,
                "balanced": avg,
                "complete": len(supported),
                "trials": len(items),
                "wins": sum(r["mean"]["paired"] == 1 for r in items),
                "mean_contrast": mean([r["mean"]["margin"] for r in supported]),
                "median_contrast": float(np.median([r["mean"]["margin"] for r in supported]))
                if supported
                else None,
                "per_listener": mean([r["mean"]["by_listener"] for r in items]),
                "per_speaker": mean([r["mean"]["by_speaker"] for r in items]),
                "earlier": sum(r["mate_position_sum_difference"] < 0 for r in items),
                "same_order_sum": sum(r["mate_position_sum_difference"] == 0 for r in items),
                "detail": items,
            }
        )
    assert len(out) == 2
    return out


def rank(v):
    """Score three roles with larger values preferred. Joint tie if any response missing."""
    if any(x is None for x in v):
        return np.full(3, 0.5)
    delta = np.subtract.outer(v, v)
    return ((delta > 1e-9).sum(1) + 0.5 * ((np.abs(delta) <= 1e-9).sum(1) - 1)) / 2


def winners(m):
    p = (m >= np.max(m) - 1.0e-10).astype(float)
    return p / p.sum()


def one(rows, method):
    by_day = defaultdict(list)
    individual = []
    supported = []
    for group in rows:
        r = [measure(s, method) for s in group]
        v = rank(r)
        top = winners(v)
        individual.append(top[0])
        if all(x is not None for x in r):
            supported.append(top[0])
        by_day[group[0].listener, group[0].day].append(v)
    decisions = np.stack([np.mean(v, axis=0) for k, v in sorted(by_day.items())])
    picks = np.array([winners(m) for m in decisions])
    assert len(picks) == 12
    return {
        "choices": len(individual),
        "eligible": len(supported),
        "one_type": mean(individual),
        "complete_only": mean(supported),
        "blocks": len(picks),
        "mean_rank": mean(decisions[:, 0]),
        "daily": mean(picks[:, 0]),
        "total": float(picks[:, 0].sum()),
        "both_mate": float(np.prod(picks[:, 0].reshape(-1, 2), axis=1).sum()),
        "agree": float((picks[::2] * picks[1::2]).sum()),
        "ranks": decisions.tolist(),
        "picks": picks.tolist(),
    }


def three(series, sex):
    possible = defaultdict(dict)
    for s in series:
        if s.sex == sex:
            possible[s.listener, s.day, s.kind][s.relation] = s
    # Pool by relation. The unfamiliar speaker can differ between call types.
    rows = [[v[k] for k in ps.RELATIONS] for v in possible.values() if len(v) == 3]
    return {method: one(rows, method) for method in METHODS}


def run(series):
    out = {sex: {"matched": blocks(series, sex), "choice": three(series, sex)} for sex in ps.TYPES}
    out["passes"] = all(r["balanced"]["mean"] >= 0.7 for r in out["female"]["matched"])
    return out
