"""Return status without an up-to-date roster. Never fit on the current day."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0442-hearing-a-nest-again")]
import match_nests as mn  # isort: skip
import numpy as np

wa = mn.wa


def confidence(d, train, test, method="voice"):
    enrolled, p = mn.fit(d, train, test, method)
    a, b = [
        np.column_stack(v)
        for v in zip(*(wa.nm.voice.matrix(d[k], train, test) for k in mn.METHODS[method]))
    ]
    means = np.stack([a[d["name"][train] == k].mean(0) for k in enrolled])
    dist = np.sqrt(np.maximum(0.0, (b * b).sum(1)[:, None] + (means * means).sum(1) - 2 * b @ means.T))
    return enrolled, p, dist


def queries(d, method="voice", minimum=1):
    date = d["date"]
    names = d["name"]
    res = []
    ok = mn.valid(d, method)
    for j, day in enumerate(sorted(set(date))[1:], 1):
        train = mn.subset_per_id(names, np.flatnonzero((date < day) & ok), minimum=minimum)
        test = np.flatnonzero((date == day) & ok)
        if not len(test) or len(np.unique(names[train])) < 2:
            continue
        enrolled, p, dist = confidence(d, train, test, method)
        decisions = []
        for bird in np.unique(names[test]):
            ix = np.flatnonzero(names[test] == bird)
            # A trial of first recording in this site. For a minimum
            # support restriction, remove previously heard but unenrolled
            # identities rather than labeling them as novel.
            known = bool(np.any((date < day) & (names == bird)))
            if known and bird not in enrolled:
                continue
            first = ix[0]
            pred = enrolled[p[first].argmax()]
            x = p[ix].max(1)
            decisions.append(
                {
                    "known": known,
                    "calls": len(ix),
                    "right": bool(pred == bird),
                    "near_right": bool(enrolled[dist[first].argmin()] == bird),
                    "first": float(x[0]),
                    "nearest": float(-dist[first].min()),
                    "mean": float(x.mean()),
                    "max": float(np.max(x)),
                    "median": float(np.median(x)),
                }
            )
        res.append({"date": j, "gallery": len(enrolled), "train": len(train), "rows": decisions})
    return res


def pairwise(x, labels):
    """Average pairwise credit using precomputed midranks and arbitrary status sets."""
    n = len(x)
    diffs = x[:, None] - x[None, :]
    wins = ((diffs > 1e-12) + 0.5 * (abs(diffs) <= 1e-12)).sum(1)
    a = labels.sum(axis=-1)
    if np.any(a == 0) or np.any(a == n):
        raise ValueError("both groups needed")
    return (labels @ wins - 0.5 * a * a) / (a * (n - a))


def criterion(days, key, rng, draws=0):
    scores = []
    parts = []
    for group in days:
        v = group["rows"]
        y = np.array([int(r["known"]) for r in v], float)
        if y.sum() == 0 or y.sum() == len(v):
            continue
        x = np.array([r[key] for r in v])
        perm = np.argsort(rng.random((draws, len(v))), axis=1)
        z = pairwise(x, np.vstack((y, y[perm])))
        parts.append([group["date"], int(y.sum()), int(len(y) - y.sum()), float(z[0])])
        scores.append(z)
    if not scores:
        return None, None
    q = np.mean(scores, axis=0)
    out = summary(q) if draws else {"score": float(q[0])}
    return {**out, "days": parts}, q


def summary(q):
    return {
        "score": float(q[0]),
        "mean": float(q.mean()),
        "at_least": int((q >= q[0] - 1e-10).sum()),
        "assignments": len(q),
        "p": float((q >= q[0] - 1e-10).mean()),
    }


def count(days):
    rows = [v for day in days for v in day["rows"]]

    def stats(known):
        use = [v for v in rows if v["known"] == known]
        if not use:
            return {"n": 0}
        return {
            "n": len(use),
            "right": sum(x["right"] for x in use),
            "near_right": sum(x["near_right"] for x in use),
            "accepted": sum(x["first"] >= 0.5 for x in use),
            "right_accepted": sum((x["first"] >= 0.5) and x["right"] for x in use),
            "quantiles": np.quantile([x["first"] for x in use], [0.0, 0.25, 0.5, 0.75, 1.0]).tolist(),
        }

    return {"known": stats(True), "novel": stats(False)}


def analyze(d, site):
    rng = np.random.default_rng(44301 if site == "A" else 44302)
    q = None
    out = {}
    for kind in ("voice", "length", "level", "background", "three"):
        days = queries(d, "voice" if kind == "three" else kind, 3 if kind == "three" else 1)
        primary = kind == "voice"
        r, values = criterion(days, "first", rng, mn.DRAWS if primary else 0)
        out[kind] = {"test": r, **count(days)}
        if primary:
            q = values
            out[kind]["records"] = days
            for key in ("nearest", "mean", "median", "max"):
                out[kind][key] = criterion(days, key, rng)[0]
    return out, q


def run(sites):
    job = wa.Run("0443 New or returning", list(sites))
    stats = []
    out = {}
    for site in sites:
        with job.stage(site):
            results, q = analyze(wa.read(site), site)
            out[site] = results
            stats.append(q)
    if sites == "AB":
        out["combined"] = summary(np.mean(stats, axis=0))
        out["passes"] = out["combined"]["score"] >= 0.65 and out["combined"]["p"] <= 0.05
    return out
