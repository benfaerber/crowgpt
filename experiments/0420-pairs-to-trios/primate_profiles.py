"""Transfer 14-bin timing profiles to later multi-caller sessions."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "0417-one-call-two-answers")]
import marmoset_times as mt  # isort: skip
import two_answers as ta  # isort: skip

from collections import defaultdict
from dataclasses import replace
from itertools import combinations

import numpy as np

l = ta.m.l


def bouts(s, fps, truncate):
    if not truncate:
        return s
    return replace(s, calls=tuple(c for c in s.calls if c.end <= 1800 * fps))


def features(groups, fps, forbidden=(), truncate=False):
    events = defaultdict(list)
    volume = defaultdict(list)
    for raw in groups:
        s = bouts(raw, fps, truncate)
        for k in s.names:
            volume[k].append(sum(c.who == k for c in s.calls))
        for a, b, d in mt.adjacent(s, fps):
            if tuple(sorted((a.who, b.who))) not in forbidden:
                events[b.who].append(d)
    return {
        k: {"gaps": np.array(events[k]), "number": len(events[k]), "rate": float(np.mean(x))}
        for k, x in volume.items()
    }


def transform(d, fps):
    """Encode exact frame bins as their centers for the 0415 histogram routine."""
    ix = bin_index(d["gaps"], fps)
    mid = 125_000 + ix * 50_000
    return {"main": mid}


def bin_index(gaps, fps):
    j = np.searchsorted(np.arange(1, 14) * fps / 2, gaps, side="right")
    if np.any(gaps < 0) or np.any(gaps > 7 * fps):
        raise ValueError("Out of window")
    return j


def report(values, test=False):
    people = np.array([v[0] for v in values])
    d = np.stack([v[1] for v in values])
    q = [l.Row(k, "trio", i, {}, 0) for k, i in enumerate(people)]
    out = l.assess(q, d, test=test)
    if test:
        out["ranks"] = l.score_matrix(d)["rank"][np.arange(len(q)), people].tolist()
    return out


def sex_rivals(records, names, sex):
    x = defaultdict(list)
    for k, dist in records:
        gap = np.array(
            [a - dist[k] for j, a in enumerate(dist) if j != k and sex[names[k]] == sex[names[j]]]
        )
        if len(gap):
            x[k].append(ta.credit(gap).mean())
    return float(np.mean([np.mean(t) for t in x.values()]))


def assignment(base, probes, sex, fps, min_ref=20, min_query=10):
    keep = sorted(k for k, r in base.items() if r["number"] >= min_ref)
    template = np.array([l.transform(transform(base[k], fps), "main") for k in keep])
    ref_med = np.array([np.median(base[k]["gaps"]) for k in keep])
    ref_count = np.array([base[k]["rate"] for k in keep])
    shape = []
    med = []
    counts = []
    n = []
    for probe in probes:
        for j, k in enumerate(keep):
            row = probe.get(k)
            if not row or row["number"] < min_query:
                continue
            h = l.transform(transform(row, fps), "main")
            shape.append((j, np.linalg.norm(template - h, axis=1)))
            med.append((j, abs(ref_med - np.median(row["gaps"]))))
            counts.append((j, abs(ref_count - row["rate"])))
            n.append([k, base[k]["number"], row["number"]])
    out = {"counts": n, "references": len(keep), "queries": len(shape)}
    if len({k for k, _ in shape}) >= 2:
        out.update(
            shape=report(shape, True),
            same_sex=sex_rivals(shape, keep, sex),
            median=report(med),
            calls=report(counts),
        )
    return out


def which(base, groups, fps):
    enrolled = sorted(k for k, r in base.items() if r["number"] >= 20)
    train = [transform(base[k], fps) for k in enrolled]
    probability = ta.response_table(train)
    results = []
    for s in groups:
        d = defaultdict(list)
        for a, b, gap in mt.adjacent(s, fps):
            d[a.who, b.who].append(gap)
        for i, j in combinations(sorted(s.names), 2):
            if i not in enrolled or j not in enrolled:
                continue
            k = next(b for b in s.names if b not in (i, j))
            x, y = d[k, i], d[k, j]
            if not x or not y:
                continue
            q, r = probability[enrolled.index(i)], probability[enrolled.index(j)]
            p1, p2 = np.median(base[i]["gaps"]), np.median(base[j]["gaps"])
            est = []
            for sign, h in ((1, x), (-1, y)):
                t = np.asarray(h)
                g = bin_index(t, fps)
                a = ta.credit(sign * (q[g] - r[g])).mean()
                b = ta.credit(sign * (p2 - p1) * ((p1 + p2) / 2 - t)).mean()
                est.append((a, b))
            acc, ctrl = np.mean(est, axis=0)
            results.append(
                {
                    "session": s.number,
                    "previous": k,
                    "possible": [i, j],
                    "n": [len(x), len(y)],
                    "profile": float(acc),
                    "median": float(ctrl),
                }
            )
    return {
        "comparisons": len(results),
        "files": len({r["session"] for r in results}),
        "total": sum(sum(r["n"]) for r in results),
        "profile": float(np.mean([r["profile"] for r in results])),
        "median": float(np.mean([r["median"] for r in results])),
        "details": results,
    }


def study(pairs, trios, sex, fps):
    history = features(pairs, fps)
    new = features(trios, fps)
    old = {tuple(sorted(g.names)) for g in pairs}
    main = assignment(history, [new], sex, fps)
    variants = {
        "main": main,
        "loose": assignment(history, [new], sex, fps, 1, 1),
        "each": assignment(history, [features([s], fps) for s in trios], sex, fps),
        "novel": assignment(history, [features(trios, fps, old)], sex, fps),
        "omit": assignment(history, [features([s for s in trios if not s.repaired], fps)], sex, fps),
        "trim": assignment(
            features(pairs, fps, truncate=True), [features(trios, fps, truncate=True)], sex, fps
        ),
    }
    score = main.get("shape", {})
    return {
        "transfer": variants,
        "passed": score.get("birds", 0) >= 10 and score["wins"] >= 0.65 and score["p"] <= 0.05,
        "which": which(history, trios, fps),
        "by_animal": {
            k: [r.get(k, {}).get("number", None) for r in (history, new)]
            for k in sorted(set(history) | set(new))
        },
    }
