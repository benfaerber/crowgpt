"""Compare two overlapping sources against the same streams at different times."""

import json
import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0199-delayed-beat"))
from timers import CACHE, save

# isort: split
from catalog import F, rows
from turns import sequences

OUT = CACHE.parent / HERE.name
__all__ = ["F"]


def runs(s):
    result = []
    for t, l in s:
        if not result or not 30 <= t - result[-1][-1] <= 110:
            result.append([t])
        else:
            result[-1].append(t)
    return [v for v in result if len(v) >= 3]


def prep(data, quality=-3.5, coverage=0.3):
    avoid = {
        v["id"]
        for v in json.loads(
            (OUT.parent / "0201-independent-overlaps/key.json").read_text()
        ).values()
    }
    result = []
    for r in data:
        if r["id"] in avoid:
            continue
        u, v = [runs(g) for g in sequences(r, quality, coverage)]
        if u and v:
            result.append((r, u, v))
    return result


def count(x, y):
    return sum(x[0] < t < x[-1] for t in y)


def offset(a, b):
    ia = np.searchsorted(a, b, side="right") - 1
    ph = []
    lasts = 0
    prior = -2
    best = 0
    for j, t in zip(ia, b):
        if not a[0] < t < a[-1]:
            continue
        p = (t - a[j]) / (a[j + 1] - a[j])
        ph.append(float(p))
        lasts = (lasts + 1 if prior + 1 == j else 1) if 0.25 <= p <= 0.75 else 0
        best = max(best, lasts)
        prior = j
    return {
        "phase": ph,
        "central": np.mean([0.25 <= p <= 0.75 for p in ph]),
        "consecutive": best,
    }


def pace(v):
    return (v[-1] - v[0]) / (len(v) - 1)


def gap(a, b):
    return abs(pace(a) - pace(b)) * 10


def matched(r, u, v, rng=None, details=True, match="any"):
    # Shift the second stream. Discard runs crossing the file boundary.
    if rng is not None:
        d = int(rng.integers(0, r["end"]))
        v = [
            [(t + d) % r["end"] for t in y]
            for y in v
            if (y[-1] + d) // r["end"] == (y[0] + d) // r["end"]
        ]
    for x, y in product(u, v):
        matches = max(count(x, y), count(y, x))
        if matches < 2:
            continue
        a, b = (x, y) if count(x, y) >= count(y, x) else (y, x)
        alternatives = []
        for anchor, orig, other in [(x, y, v), (y, x, u)]:
            for t in other:
                if t[0] <= anchor[-1] and t[-1] >= anchor[0]:
                    continue
                if match in ("size", "local") and min(6, len(orig)) != min(6, len(t)):
                    continue
                if match == "local" and abs(t[0] - orig[0]) > 3000:
                    continue
                alternatives.append(gap(anchor, t))
        item = {
            "id": r["id"],
            "who": r["who"],
            "species": r["species"],
            "gap": gap(a, b),
            "ref": np.mean(alternatives) if alternatives else None,
        }
        if details:
            item.update(a=a, b=b, sides=0 if a is x else 1, **offset(a, b))
        yield item


def sample(records, **kwargs):
    return [z for r, x, y in records for z in matched(r, x, y, **kwargs)]


def contributor_means(g, comparison=True):
    by = defaultdict(lambda: defaultdict(list))
    for z in g:
        if comparison and z["ref"] is None:
            continue
        x = (
            [z["gap"], z["ref"]]
            if comparison
            else [z["gap"], z["central"], float(z["consecutive"] >= 3)]
        )
        by[z["who"]][z["id"]].append(x)
    return np.array(
        [np.mean([np.mean(v, axis=0) for v in f.values()], axis=0) for f in by.values()]
    )


def summary(g):
    result = {
        "all": len(g),
        "files": len({z["id"] for z in g}),
        "contributors": len({z["who"] for z in g}),
        "three": sum(z["consecutive"] >= 3 for z in g),
        "four": sum(z["consecutive"] >= 4 for z in g),
    }
    if not g:
        return result
    overall = contributor_means(g, False)
    result.update(
        gap_ms=overall[:, 0].mean(),
        central=overall[:, 1].mean(),
        three_rate=overall[:, 2].mean(),
    )
    z = contributor_means(g)
    if len(z):
        d = z[:, 1] - z[:, 0]
        w = np.random.default_rng(204).exponential(size=(5000, len(z)))
        result.update(
            matched=sum(v["ref"] is not None for v in g),
            people=len(z),
            gap_now=z[:, 0].mean(),
            gap_other=z[:, 1].mean(),
            gain=[d.mean(), *np.quantile((w @ d) / w.sum(axis=1), [0.025, 0.975])],
            positive=int(sum(d > 0)),
        )
    return result


def shift_stats(records, rng):
    z = contributor_means(sample(records, rng=rng, details=False))
    if len(z):
        return [len(z), np.mean(z[:, 1] - z[:, 0])]


def study(part):
    data = rows(int(part[-1]), part.startswith("other"))
    result = {}
    OUT.mkdir(exist_ok=True, parents=True)
    for label, opts in [
        ("main", {}),
        ("strict", {"quality": -2}),
        ("wide", {"quality": -5}),
        ("strong", {"coverage": 0.5}),
    ]:
        records = prep(data, **opts)
        g = sample(records)
        if label == "main":
            save(OUT / f"{part}.json", g)
            for name in ["size", "local"]:
                result[name] = summary(sample(records, match=name))
        result[label] = summary(g)
    print(part, result["main"])
    print("size", result["size"].get("people"), result["size"].get("gain"))
    save(HERE / f"{part}.json", result)
