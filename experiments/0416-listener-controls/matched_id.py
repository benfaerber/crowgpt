"""Same stimulus, equal-sized profiles and similar alternatives for 0415."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import name_audit as a  # isort: skip


from collections import defaultdict
from itertools import combinations

import numpy as np

l = a.lid
rep = a.rep
BINS = np.arange(100, 801, 50) * 1000


def close_rivals(ref, q, method):
    base = np.array(
        [len(r["main"]) if method == "number" else l.transform(r, method)[0] for r in ref], float
    )
    d = l.distances(ref, q, "main")
    y = np.array([r.person for r in q])
    delta = abs(base[y, None] - base)
    idx = np.arange(len(q))
    delta[idx, y] = np.inf
    cutoff = np.sort(delta)[:, 4]
    keep = delta <= cutoff[:, None]
    gap = d - d[idx, y, None]
    p = (gap > 1e-12) + 0.5 * (abs(gap) <= 1e-12)
    value = (keep * p).sum(1) / keep.sum(1)
    by = l.aggregate(y, value)
    return {
        "wins": float(by.mean()),
        "birds": len(by),
        "max_rivals": int(keep.sum(1).max()),
        "values": by.tolist(),
    }


def draw(rng, counts, n, drops):
    """Draw event indices uniformly without replacement via bin counts."""
    x = rng.multivariate_hypergeometric(counts, n, size=drops)
    e = np.pad(x, ((0, 0), (1, 1)), mode="symmetric")
    sm = e[:, :-2] + 2 * e[:, 1:-1] + e[:, 2:]
    return np.sqrt(sm / (4 * n))


def thin(ref, q, cap, draws=300):
    rng = np.random.default_rng(416 + cap)
    base = [np.histogram(r["main"], BINS)[0] for r in ref]
    limit = min(cap, min(t.sum() for t in base))
    y = np.array([r.person for r in q])
    sample = []
    n_taken = []
    for r in q:
        target = np.histogram(r.data["main"], BINS)[0]
        n = min(limit, int(target.sum()))
        n_taken.append(n)
        if not n:
            sample.append(np.zeros((draws, len(ref))))
            continue
        a = np.stack([draw(rng, b, n, draws) for b in base], axis=1)
        x = draw(rng, target, n, draws)
        sample.append(np.linalg.norm(a - x[:, None, :], axis=2))
    gap = np.stack(sample)
    diff = gap - gap[np.arange(len(y)), :, y, None]
    win = (((diff > 1e-12) + 0.5 * (abs(diff) <= 1e-12)).sum(-1) - 0.5) / (len(ref) - 1)
    by = l.aggregate(y, win)
    return {
        "cap": cap,
        "draws": draws,
        "min": int(min(n_taken)),
        "at_cap": int(sum(v == cap for v in n_taken)),
        "wins": float(by.mean()),
        "draw_quantiles": np.quantile(by.mean(axis=0), [0.025, 0.975]).tolist(),
        "by_bird": by.mean(1).tolist(),
    }


def assignment(profiles, refs):
    arr = np.stack([l.transform({"main": x}, "main") for x in profiles])
    enrolled = np.stack([l.transform(r, "main") for r in refs])
    distance = np.linalg.norm(arr[:, None] - enrolled, axis=2)
    margin = distance[:, ::-1].trace() - distance.trace()
    if not np.isfinite(margin):
        return {"credit": 0.5, "margin": None}
    return {
        "credit": float(0.5 + 0.5 * np.sign(margin)) if abs(margin) > 1e-12 else 0.5,
        "margin": float(margin),
    }


def common(u, x, kind):
    old = kind == "live"
    return {"heard": u["old" if old else "new"][x], "delay": u["first_lag" if old else "next_lag"][x]}


def shared(ref):
    data, _, labels = rep.inputs()
    mapping = l.audit.replay_map()
    design, _ = l.audit.sd.book()
    people = sorted({who for _, p in design.values() for who in p})
    pairs = []
    for k, v in labels.items():
        if not v[2]:
            pairs.append(("live", k, k, mapping[k][2], v[1]))
    for k, j in combinations(labels, 2):
        if mapping[k][:2] == mapping[j][:2] and labels[k][1] != labels[j][1]:
            pairs.append(("replay", k, j, labels[k][1], labels[j][1]))
    results = defaultdict(list)
    for kind, k, j, w, h in pairs:
        u, v = data[k], data[j]
        same, x, y = np.intersect1d(u["index"], v["index"], assume_unique=True, return_indices=True)
        assert np.all(u["time"][x] == v["time"][y])
        a, b = common(u, x, kind), common(v, y, "replay")
        refs = [ref[people.index(z)] for z in (w, h)]
        out = {
            "source": mapping[k][0],
            "sessions": [mapping[k][0] if kind == "live" else k, j],
            "same": len(same),
        }
        for name, mask in {
            "full": np.ones(len(same), bool),
            "both": a["heard"] & b["heard"],
            "precise": u["precise"][x] & v["precise"][y],
            "remove": ~(u["near"][x] | v["near"][y]),
        }.items():
            profiles = [z["delay"][mask & z["heard"]] for z in (a, b)]
            out[name] = {
                "available": int(mask.sum()),
                "replies": list(map(len, profiles)),
                **assignment(profiles, refs),
            }
        results[kind].append(out)
    summary = {}
    for key, records in results.items():
        summary[key] = {"pairs": len(records), "by_rule": {}}
        for name in ("full", "both", "precise", "remove"):
            r = [x[name] for x in records]
            summary[key]["by_rule"][name] = {
                "scored": sum(s["margin"] is not None for s in r),
                "credit": sum(s["credit"] for s in r),
                "replies": np.sum([s["replies"] for s in r], axis=0).tolist(),
                "available": sum(s["available"] for s in r),
            }
        summary[key]["records"] = records
    return summary
