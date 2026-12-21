"""Repeatability of the direction of short delays between callers."""

import itertools
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0258-who-follows"))
from transitions import by, inventory, save, switches, trains

__all__ = [
    "HERE",
    "by",
    "daily",
    "inventory",
    "prepared",
    "save",
    "score",
    "switches",
    "trains",
]


def features(r):
    a, b = r["pre"], r["post"]
    return [
        np.log(r["n_next"]),
        np.log(r["n_prev"]),
        r["n_next"] / (r["n_next"] + r["n_prev"]),
        np.log(r["size"]),
        np.log(a["n"]),
        np.log(b["n"]),
        int(a["n"] == 1),
        int(b["n"] == 1),
        np.log(a["duration"][-1]),
        np.log(b["duration"][0]),
        np.log(a["end"] - a["onset"]),
        np.log(b["end"] - b["onset"]),
    ]


def prepared(g):
    h = [
        r
        | {
            "speed": np.exp(-r["gap"]),
            "short": int(r["gap"] <= 0.30 + 1e-8),
            "second": int(r["gap"] <= 1 + 1e-8),
            "log_speed": -np.log(0.1 + r["gap"]),
            "active": r["n_next"] / (r["n_next"] + r["n_prev"]),
            "decay_3": np.exp(-r["gap"] / 3),
        }
        for r in g
        if r["safe"] and r["gap"] <= 60 + 1e-8
    ]
    if not h:
        return []
    x, y = np.array([features(r) for r in h]), np.array([r["speed"] for r in h])
    for pair in by(h, "pair"):
        mask = np.array([r["pair"] == pair for r in h])
        for label, n in (("rates", 4), ("adjusted", x.shape[1])):
            if mask.all():
                residual = y[mask]
            else:
                m = make_pipeline(StandardScaler(), Ridge(alpha=10))
                m.fit(x[~mask, :n], y[~mask])
                residual = y[mask] - m.predict(x[mask, :n])
            for i, s in zip(np.flatnonzero(mask), residual, strict=True):
                h[i][label] = s
    return h


def daily(h, key="speed", matched=False):
    rows = []
    for (pair, file), v in by(h, "pair", "file").items():
        sides = by(v, "sign")
        if len(sides) != 2:
            continue
        if matched:
            eligible = [
                (i, j)
                for i, j in itertools.product(sides[1], sides[-1])
                if all(
                    i[k]["n"] == j[k]["n"]
                    and abs(i[k]["duration"][w] - j[k]["duration"][w]) <= 0.15
                    for k, w in (("pre", -1), ("post", 0))
                )
            ]
            if not eligible:
                continue
            d = np.mean([i[key] - j[key] for i, j in eligible])
        else:
            d = sum(k * np.mean([r[key] for r in sides[k]]) for k in (1, -1))
        rows.append(
            {
                "pair": pair,
                "file": file,
                "date": v[0]["date"],
                "diff": d,
                "n": len(v),
                "n_quick": sum(r["short"] for r in v),
            }
        )
    return [
        {
            "pair": p,
            "date": date,
            "diff": np.mean([r["diff"] for r in v]),
            "files": len(v),
            "n": sum(r["n"] for r in v),
            "n_quick": sum(r["n_quick"] for r in v),
        }
        for (p, date), v in by(rows, "pair", "date").items()
    ]


def test(matrix, mc=200000):
    assert np.all(np.diag(matrix) == 0)
    obs = matrix.sum()
    n = matrix.shape[0]
    exact = n <= 17
    rng = np.random.default_rng(259)
    total = 2**n if exact else mc
    hits = 0
    tol = 1e-11 * max(np.sum(abs(matrix)), 1e-15)
    for i in range(0, total, 4096):
        j = min(i + 4096, total)
        bits = (
            (np.arange(i, j)[:, None] >> np.arange(n)) % 2
            if exact
            else rng.integers(0, 2, (j - i, n))
        )
        f = 1.0 - 2 * bits
        z = np.sum((f @ matrix) * f, axis=1)
        hits += int(np.sum(z >= obs - tol))
    return {
        "p": hits / total if exact else (1 + hits) / (1 + total),
        "flips": total,
        "exact": exact,
        "at_least": hits,
    }


def score(h, key="speed", min_days=3, primary=False, matched=False):
    d = daily(h, key, matched)
    groups = {k: v for k, v in by(d, "pair").items() if len(v) >= min_days}
    r = [x for v in groups.values() for x in v]
    dates = {k: i for i, k in enumerate(sorted(by(r, "date")))}
    matrix = np.zeros((len(dates), len(dates)))
    out = {
        "input_switches": len(h),
        "pair_days": len(d),
        "retained_pair_days": len(r),
        "retained_switches": sum(x["n"] for x in r),
        "retained_quick": sum(x["n_quick"] for x in r),
        "pairs": len(groups),
        "dates": len(dates),
        "passes": False if primary else None,
    }
    if not groups:
        return out
    detail = []
    for v in groups.values():
        products = []
        denom = len(groups) * len(v) * (len(v) - 1) / 2
        for i, j in itertools.combinations(v, 2):
            z = i["diff"] * j["diff"]
            matrix[dates[i["date"]], dates[j["date"]]] += z / denom
            products.append(z)
        t = np.array(products)
        hit = t > 1e-14
        miss = t < -1e-14
        detail.append(
            {
                "days": len(v),
                "switches": sum(x["n"] for x in v),
                "score": np.mean(t),
                "abs_difference": abs(np.mean([x["diff"] for x in v])),
                "agree": sum(hit),
                "opposite": sum(miss),
                "comparisons": len(t),
            }
        )
    a = np.array([v["score"] for v in detail])
    assert abs(np.mean(a) - matrix.sum()) < 1e-10
    out.update(
        statistic=a.mean(),
        agree=sum(v["agree"] for v in detail),
        opposite=sum(v["opposite"] for v in detail),
        comparisons=sum(v["comparisons"] for v in detail),
        positive_pairs=int(sum(a > 1e-14)),
    )
    if len(groups) > 1:
        drop = (a.sum() - a) / (len(groups) - 1)
        out["leave_pair_out"] = [min(drop), max(drop)]
        removed = [
            np.mean([x for k, x in zip(groups, a, strict=True) if bird not in k])
            for bird in set(itertools.chain(*groups))
            if any(bird not in k for k in groups)
        ]
        out["leave_bird_out"] = [min(removed), max(removed)]
    if primary:
        out.update(test(matrix))
        out["detail"] = sorted(detail, key=lambda v: -v["days"])
        out["passes"] = bool(
            len(groups) >= 3
            and len(dates) >= 12
            and a.mean() > 0
            and out["p"] < 0.05
            and out["leave_pair_out"][0] > 0
        )
    return out
