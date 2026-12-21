"""Decompose timing changes and test predictions of a simple fatigue account."""

import json
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0147-how-early-is-count-predictable"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "0138-caw-endings"))
import pickle

from endings import aggregate, summary
from measure import OUT


def slope(a):
    t = np.arange(len(a), dtype=float)
    t -= t.mean()
    return float(t @ a / (t @ t))


def measure(r):
    a, b = r["spans"].astype(float).T * 10
    level = r["levels"].astype(float)
    duration = (b - a)[:-1]
    gap = a[1:] - b[:-1]
    interval = np.diff(a)
    assert np.allclose(duration + gap, interval)
    width = r["w6"][:-1] * 10
    return {
        "interval": slope(interval),
        "duration": slope(duration),
        "gap": slope(gap),
        "own_width": slope(width),
        "remainder": slope(interval - width),
        "level": slope(level),
        "level_change": level[-1] - level[0],
        "early_change": level[1] - level[0],
        "last_change": level[-1] - level[-2],
        "strict_decline": float(np.all(np.diff(level) < 0)),
        "prior_level": slope(level[:-1]),
        "first_interval": interval[0],
    }


def stat(rows, keys=None):
    if not rows:
        return {}
    out = {"sequences": len(rows)}
    for key in keys or rows[0]["m"]:
        out[key] = summary(
            aggregate([r["who"] for r in rows], [r["m"][key] for r in rows])
        )
    return out


def matched(rows, key):
    g = defaultdict(list)
    pairs = defaultdict(list)
    for r in rows:
        g[r["rid"], r["n"]].append(r)
    for group in g.values():
        for a, b in combinations(group, 2):

            def exposure(row):
                if key in ("before", "after"):
                    return float(row[key]) / 100
                return -row["m"][key]

            delta = exposure(a) - exposure(b)
            if not np.isfinite(delta) or delta == 0:
                continue
            if key in ("before", "after") and abs(delta) < 1:
                continue
            if delta < 0:
                a, b = b, a
            m = {
                k: a["m"][k] - b["m"][k]
                for k in ("interval", "gap", "level", "first_interval")
            }
            m["exposure"] = abs(delta)
            pairs[a["who"]].append(m)
    if not pairs:
        return {}
    effects = {
        k: summary(np.array([np.mean([m[k] for m in v]) for v in pairs.values()]))
        for k in ("interval", "gap", "level", "first_interval", "exposure")
    }
    return dict(pairs=sum(map(len, pairs.values())), **effects)


def evaluate(rows):
    for r in rows:
        r["m"] = measure(r)
    out = {"all": stat(rows)}
    for key, condition in [
        ("clean", lambda r: r["clean"]),
        ("maintained", lambda r: r["m"]["level"] >= 0),
        ("last_louder", lambda r: r["m"]["level_change"] >= 0),
        ("steady", lambda r: np.ptp(r["levels"]) <= 3),
        ("long", lambda r: r["n"] >= 6),
    ]:
        out[key] = stat(
            [r for r in rows if condition(r)], ["interval", "duration", "gap", "level"]
        )
    for n in range(4, 9):
        fixed = [r for r in rows if r["n"] == n]
        if not fixed:
            continue
        out[str(n)] = stat(fixed, ["interval", "duration", "gap", "level"])
        out[str(n)]["level_relative_to_first"] = [
            float(
                aggregate(
                    [r["who"] for r in fixed],
                    [r["levels"][k] - r["levels"][0] for r in fixed],
                ).mean()
            )
            for k in range(n)
        ]
    for key in ("before", "after", "level", "prior_level"):
        out["matched_" + key] = matched(rows, key)
    return out


def main():
    with (OUT / "sequences.pkl").open("rb") as f:
        data = pickle.load(f)
    groups = defaultdict(list)
    for r in data:
        if r["n"] >= 4:
            groups[r["group"]].append(r)
    result = {g: evaluate(rows) for g, rows in groups.items()}
    main = result["test"]
    ps = {
        "level": main["all"]["level"]["p"],
        "rest": main["matched_before"]["interval"]["p"],
        "coupling": main["matched_level"]["interval"]["p"],
    }
    adj = 0.0
    result["holm"] = {}
    for i, (k, p) in enumerate(sorted(ps.items(), key=lambda kv: kv[1])):
        adj = max(adj, min(1.0, (len(ps) - i) * p))
        result["holm"][k] = adj
    (HERE / "results.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    print(result["holm"])
    for key in groups:
        out = result[key]
        print(
            key,
            {
                k: round(out["all"][k]["mean"], 3)
                for k in (
                    "interval",
                    "duration",
                    "gap",
                    "level",
                    "early_change",
                    "last_change",
                )
            },
            out["matched_before"].get("interval"),
        )


if __name__ == "__main__":
    main()
