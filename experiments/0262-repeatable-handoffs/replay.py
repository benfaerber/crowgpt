"""How often can a direction learned on different days be recovered?"""

import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0259-validate-turns"))
from direction import by, daily, prepared, save, score, switches, trains

# isort: split
sys.path.insert(0, str(HERE.parent / "0263-recording-conditions"))
from metadata import codes, date_key

__all__ = [
    "HERE",
    "by",
    "codes",
    "eligible",
    "forecasts",
    "prepared",
    "replace",
    "report",
    "save",
    "score",
    "switches",
    "trains",
]


def replace(g, m, mode, month=False):
    result = []
    for r in g:
        d = date_key(m[r["file"]], mode)
        if d is None:
            continue
        if month:
            t = date.fromordinal(d)
            d = t.year * 12 + t.month - 1
        result.append(r | {"date": d})
    return result


def eligible(g, min_days=3):
    d = daily(g)
    selected = {k for k, v in by(d, "pair").items() if len(v) >= min_days}
    return [
        r
        for (p, _), v in by(g, "pair", "file").items()
        if p in selected and len(by(v, "sign")) == 2
        for r in v
    ]


def forecasts(g, forward=False, min_train=1, window=0):
    """Every other-date input excludes the target date and, if asked, all later dates."""
    days = daily(g)
    act = daily(g, "active")

    def use(d, t):
        return d < t - window if forward else abs(d - t) > window

    rows = []
    for (pair, t), v in by(g, "pair", "date").items():
        train = [r["diff"] for r in days if r["pair"] == pair and use(r["date"], t)]
        if len(train) < min_train:
            continue
        activity = [r["diff"] for r in act if r["pair"] == pair and use(r["date"], t)]
        # Estimate a bird effect using only switches involving different partners.
        # Unit is a pair-day, equally weighted across that bird's observations.
        v_else = defaultdict(list)
        for r in days:
            if r["pair"] == pair or not use(r["date"], t):
                continue
            a, b = r["pair"]
            v_else[a].append(-r["diff"])
            v_else[b].append(r["diff"])
        a, b = pair
        both = bool(v_else[a] and v_else[b])
        individual = (np.mean(v_else[b]) if v_else[b] else 0) - (
            np.mean(v_else[a]) if v_else[a] else 0
        )
        for r in v:
            diff = 0 if abs(np.mean(train)) < 1e-10 else np.mean(train)
            rows.append(
                r
                | {
                    "learned": np.sign(diff) * r["sign"],
                    "strong": abs(diff) > 0.01,
                    "activity": np.sign(round(float(np.mean(activity)), 10))
                    * r["sign"],
                    "now": np.sign(r["n_next"] - r["n_prev"]),
                    "elsewhere": np.sign(round(float(individual), 10)) * r["sign"]
                    if both
                    else np.nan,
                    "other": np.sign(round(float(individual), 10)) * r["sign"]
                    if v_else[a] or v_else[b]
                    else np.nan,
                }
            )
    return rows


def performance(h, k):
    z = [r for r in h if np.isfinite(r[k])]
    if not z:
        return {"n": 0}

    def mean(v):
        return 0.5 + 0.5 * np.mean([r[k] for r in v])

    return {
        "n": len(z),
        "correct": sum(r[k] > 0 for r in z),
        "wrong": sum(r[k] < 0 for r in z),
        "ties": sum(r[k] == 0 for r in z),
        "fraction": mean(z),
        "pairs": len(by(z, "pair")),
        "days": len(by(z, "date")),
        "pair_mean": np.mean([mean(v) for v in by(z, "pair").values()]),
        "day_mean": np.mean([mean(v) for v in by(z, "date").values()]),
    }


def report(g, extended=False):
    q = [r for r in g if r["gap"] <= 1 + 1e-8]
    out = {"all": performance(g, "learned"), "quick": performance(q, "learned")}
    for sign in [-1, 0, 1]:
        v = [r for r in g if r["learned"] == sign]
        out[str(sign)] = {
            "switches": len(v),
            "quick": sum(r["gap"] <= 1 + 1e-8 for r in v),
        }
    if extended:
        out.update(
            {
                "by_pair": [
                    performance(v, "learned")
                    for v in sorted(by(q, "pair").values(), key=len, reverse=True)
                ],
                "comparators": {
                    k: performance(q, k)
                    for k in ("activity", "now", "elsewhere", "other")
                },
                "strong": performance([r for r in q if r["strong"]], "learned"),
                "also_elsewhere": performance(
                    [r for r in q if np.isfinite(r["elsewhere"])], "learned"
                ),
                "ranges": {
                    f"{l}_{u}": performance(
                        [r for r in g if l + 1e-8 < r["gap"] <= u + 1e-8], "learned"
                    )
                    for l, u in [(-1, 0.3), (0.3, 1), (1, 3), (3, 10), (10, 60)]
                },
            }
        )
        agree = []
        for k, v in by(q, "pair").items():
            rest = [r for r in q if r["pair"] != k]
            if rest:
                agree.append(performance(rest, "learned")["fraction"])
        if agree:
            out["leave_pair_range"] = [min(agree), max(agree)]
    return out
