"""Check great tit feeding and mobbing at trial level."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0396-live-and-replayed")]
import call_tables as ct  # isort: skip

import hashlib
import os
from collections import Counter, defaultdict

import numpy as np

DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()

from itertools import combinations, product

SOURCE = DATA / "research" / "outside-food-mobbing"
DIGEST = {
    "acoustic": "294d9513d8799f2e21f7e74f459ee903bd2d16c0109bc72fa21e957d8d332fce",
    "rate": "39a735c7115ea928f1a39291f9da1f0cd921ab83d98725962d5c3d270dca8832",
    "counts": "34d3266d13f4f1849bb99cf18b9bbf02251b3c2a2f44b183d47fa3a1e19ef310",
}


def table(key):
    path = SOURCE / (key + ".xlsx")
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST[key]:
        raise ValueError("Check worksheet version")
    (rows,) = ct.sheets(path).values()
    return rows[1:]


def read():
    a, b, c = [table(k) for k in ("acoustic", "rate", "counts")]
    assert len(a) == 26 and len(b) == 34 and len(c) == 88
    totals = defaultdict(dict)
    for q in c:
        key = (int(q["A"]), q["C"])
        assert q["B"] not in totals[key]
        totals[key][q["B"]] = int(q["D"])
    assert len(totals) == 34
    rates = []
    info = {}
    for q in b:
        key = (int(q["A"]), q["B"])
        assert key not in info
        flock = int(q["E"])
        n = int(q["C"])
        src = totals[key]
        assert sum(src.values()) == n and n > 0 and flock > 0
        assert abs(n / flock / 3 - float(q["D"])) < 1.0e-6
        info[key] = flock
        assert q["B"] in ("Food", "sparrowhawk")
        rates.append(
            {
                "site": key[0],
                "food": q["B"] == "Food",
                "per_bird": n / flock / 3,
                "total": n,
                "D": src.get("D", 0),
                "flock": flock,
            }
        )
    t = Counter(i for i, k in totals)
    repeat = {i for i, z in t.items() if z > 1}
    assert len(repeat) == 1
    disagreements = 0
    calls = []
    for q in a:
        site = int(q["A"])
        assert q["D"] in ("Feeding", "Sperber")
        food = q["D"] == "Feeding"
        key = (site, "Food" if food else "sparrowhawk")
        assert totals[key]["D"] >= 1
        group = int(q["B"])
        disagreements += int(info[key] != group)
        count, note, duration, pause = map(float, (q["F"], q["G"], q["H"], q["I"]))
        assert min(note, pause) > 0
        calls.append(
            {
                "food": food,
                "month": q["E"],
                "flock": group,
                "note": note,
                "pause": pause,
                "call": duration,
                "n": count,
                "duty": note / (note + pause),
                "site": site,
                "mismatch": info[key] != group,
            }
        )
    assert len({q["site"] for q in calls}) == len(calls)
    return (
        calls,
        rates,
        repeat,
        {
            "rate_totals": len(totals),
            "ids": len(t),
            "repeated_ids": len(repeat),
            "D_positive": sum("D" in z for z in totals.values()),
            "acoustic": len(calls),
            "size_conflicts": disagreements,
            "few_D": sum(
                totals[q["site"], "Food" if q["food"] else "sparrowhawk"]["D"] < 5 for q in calls
            ),
            "out_of_season": sum(q["month"] in ("April", "May", "June", "July") for q in calls),
        },
    )


def order(x):
    return np.where(x > 1.0e-10, 1, np.where(x < -1e-10, 0, 0.5))


def pair_score(x, y, group):
    use = (y[:, None] & ~y[None, :]) & (group[:, None] == group[None, :])
    ranks = order((x[:, None] - x[None, :])[use])
    if not len(ranks):
        return {"pairs": 0}
    return {
        "pairs": len(ranks),
        "wins": int((ranks == 1).sum()),
        "ties": int((ranks == 0.5).sum()),
        "rank": float(ranks.mean()),
    }


def reference(x, y, group):
    opts = []
    for g in sorted(set(group)):
        ix = np.flatnonzero(group == g)
        opts.append(list(combinations(ix, int(y[ix].sum()))))
    ranks = order(x[:, None] - x[None, :]) * (group[:, None] == group[None, :])
    # Within-month positive-vs-positive wins are constant (half per ordered pair).
    v = ranks.sum(1)
    actual = float(v[y].sum())
    counts = np.array([v[list(sum(choice, ()))].sum() for choice in product(*opts)])
    return {
        "arrangements": len(counts),
        "at_least": int((counts >= actual).sum()),
        "tail": float((counts >= actual).mean()),
    }


def cutoff(x, y):
    choices = np.unique(x)
    pred = x[:, None] >= choices
    delta = pred[y].sum(0) * (~y).sum() - pred[~y].sum(0) * y.sum()
    return choices[np.argmax(delta)]


def metrics(y, p):
    return {
        "food": int(y.sum()),
        "hawk": int((~y).sum()),
        "tp": int(p[y].sum()),
        "fp": int(p[~y].sum()),
        "accuracy": float(np.mean(p == y)),
        "balanced": float(0.5 * (p[y].mean() + (~p[~y]).mean())),
    }


def held(x, y, group):
    p = np.zeros(len(x), bool)
    cuts = []
    for k in sorted(set(group)):
        test = group == k
        cut = cutoff(x[~test], y[~test])
        p[test] = x[test] >= cut
        cuts.append(float(cut))
    return {**metrics(y, p), "cut_range": [min(cuts), max(cuts)]}


def check(data, acoustic):
    det = (
        {"duty": 1, "note": 1, "pause": -1, "n": 1, "call": 1, "flock": -1}
        if acoustic
        else {"per_bird": -1, "total": -1, "D": -1, "flock": -1}
    )
    y = np.array([q["food"] for q in data], bool)
    group = np.array([q["month" if acoustic else "site"] for q in data])
    both = np.array([f"{q['month']}_{q['flock']}" for q in data]) if acoustic else None
    size = np.array([q["flock"] for q in data])
    out = {}
    for key, direction in det.items():
        x = np.asarray([q[key] for q in data], float) * direction
        z = {
            "all": pair_score(x, y, np.zeros(len(x))),
            "same_size": pair_score(x, y, size),
            "held": held(x, y, group),
            "sign": direction,
            "median": [float(np.median(x[y]) * direction), float(np.median(x[~y]) * direction)],
        }
        if acoustic:
            z["same_month"] = pair_score(x, y, group)
            z["same_month_size"] = pair_score(x, y, both)
            z["months"] = {
                str(k): {
                    "food": int(y[group == k].sum()),
                    "hawk": int((~y[group == k]).sum()),
                    **pair_score(x[group == k], y[group == k], group[group == k]),
                }
                for k in sorted(set(group))
            }
            z["reference"] = reference(x, y, group)
        out[key] = z
    if acoustic:
        p = np.array([y[group == k].mean() > 0.5 for k in group])
        out["month_in_sample"] = metrics(y, p)
    return out


def main():
    a, b, repeat, diag = read()
    out = {
        "audit": diag,
        "acoustic": check(a, True),
        "counts": check(b, False),
        "season": check([q for q in a if q["month"] not in ("April", "May", "June", "July")], True),
        "no_conflict": check([q for q in a if not q["mismatch"]], True),
        "unique": check([q for q in b if q["site"] not in repeat], False),
    }
    out["passes"] = out["acoustic"]["duty"]["same_month"]["rank"] >= 0.8
    return out


def count_audit():
    """Follow-up after finding disjoint ranges among the active trials."""
    _, rows, _, _ = read()
    original = table("counts")
    paper = {
        "Food": [3.83, 15.74, 13.19, 41.70, 14.47, 0.85, 2.13, 5.11, 2.98],
        "sparrowhawk": [0.44, 9.05, 0.38, 85.42, 4.02, 0, 0, 0.69, 0],
    }
    for k, target in paper.items():
        q = Counter()
        for r in original:
            if r["C"] == k:
                q[r["B"]] += int(r["D"])
        assert all(
            round(100 * q[c] / sum(q.values()), 2) == v for c, v in zip("ABCDEGHIM", target, strict=True)
        )
    y = np.array([r["food"] for r in rows])
    d = np.array([r["D"] for r in rows])
    n = np.array([r["total"] for r in rows])
    site = np.array([r["site"] for r in rows])
    flock = np.array([r["flock"] for r in rows])
    high = d[y].max()
    low = d[~y].min()
    assert high < low
    out = {
        "D_totals": [int(d[y].sum()), int(d[~y].sum())],
        "totals": [int(n[y].sum()), int(n[~y].sum())],
        "food": sorted(d[y].tolist()),
        "hawk": sorted(d[~y].tolist()),
        "worst_gap": int(low - high),
        "best_midpoint": float(0.5 * (low + high)),
    }
    for key, x in (("share", d / n), ("D_per_min_bird", d / flock / 3), ("total", n), ("D", d)):
        out[key] = {
            "all": pair_score(-x, y, np.zeros(len(y))),
            "held_site": held(-x, y, site),
            "held_size": held(-x, y, flock),
        }
        pairs = y[:, None] & ~y[None, :]
        for delta in [1, 1.25, 2]:
            keep = pairs & (n[:, None] <= delta * n[None, :]) & (n[None, :] <= delta * n[:, None])
            score = order((x[None, :] - x[:, None])[keep])
            out[key][str(delta)] = {
                "pairs": int(keep.sum()),
                "wins": int((score == 1).sum()),
                "ties": int((score == 0.5).sum()),
            }
    for k, groups in (("site", site), ("flock", flock)):
        p = np.zeros(len(y), bool)
        cuts = []
        for g in np.unique(groups):
            test = groups == g
            r = (d[y & ~test].max() + d[~y & ~test].min()) / 2
            p[test] = d[test] <= r
            cuts.append(float(r))
        out["mid_" + k] = {**metrics(y, p), "range": [min(cuts), max(cuts)]}
    return out
