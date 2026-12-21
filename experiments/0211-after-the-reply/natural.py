"""Compare natural stream entries with no entry yet, then check phase."""

import json

import numpy as np
from split import HERE, MAIN, OUT, F, save

# isort: split
from beat import contributor_means, matched, runs
from beat import summary as phase_summary
from turns import contrasts, groups, summary

__all__ = ["F"]


def data(half):
    return [r for r in json.loads((OUT / "scan.json").read_text()) if r["half"] == half]


def near(first, second, tol=6):
    return sum(any(abs(s - t) <= tol for s, _ in second) for t, _ in first)


def process(records, threshold=0.5, coverage=0.3, dedup=1.1):
    items = []
    for r in records:
        sig = []
        for events in r["events"][str(threshold)]:
            t = [
                (a, l)
                for a, b, p, l, v in events
                if any(
                    x * 100 <= p + r["start"] < y * 100 and prob >= coverage
                    for x, y, prob in r["det"]
                )
            ]
            sig.append(t)
        small = min(map(len, sig))
        if not small or near(*sig) > small * dedup:
            continue
        items.append((r, sig))
    return items


def collect(items, opts=None, rng=None):
    turns = []
    duets = []
    if opts is None:
        opts = {}
    for r, s in items:
        if rng is not None:
            d = int(rng.integers(0, r["end"]))
            s = [s[0], sorted(((a + d) % r["end"], l) for a, l in s[1])]
        if max(map(len, s)) < 2:
            continue
        meta = {"test": r["test"], "start": r["start"]}
        turns.extend(z | meta for z in contrasts(r, s, **opts))
        if min(map(len, s)) >= 3:
            duets.extend(z | meta for z in matched(r, *[runs(t) for t in s]))
    return turns, duets


def positions(g):
    bins = np.arange(0, 1.01, 0.1)
    if not g:
        return {}
    totals = np.array([t for z in g for t in z["phase"]])
    distances = [
        min(abs(b - a) for a in z["a"])
        for z in g
        for b in z["b"]
        if z["a"][0] < b < z["a"][-1]
    ]
    return {
        "intervening": len(totals),
        "histogram": np.histogram(totals, bins)[0].tolist(),
        "coincident": sum(very == 0 for very in distances),
        "within60": sum(very <= 6 for very in distances),
        "near_fraction": np.mean(np.array(distances) <= 6),
    }


def measure(items, opts=None, detail=None):
    turns, duets = collect(items, opts=opts)
    if detail:
        save(OUT / f"{detail}.json", {"turns": turns, "overlaps": duets})
    return {
        "halves": len(items),
        "files": len({r["id"] for r, _ in items}),
        "turns": summary(turns),
        "overlaps": phase_summary(duets),
        "positions": positions(duets),
    }


def test(half):
    records = data(half)
    out = {}
    for species in ["all", MAIN, "other"]:
        g = [
            r
            for r in records
            if species == "all" or (r["species"] == MAIN) == (species == MAIN)
        ]
        result = {}
        for label, a, b in [
            ("primary", {}, {}),
            ("low", {"threshold": 0.25}, {}),
            ("high", {"threshold": 0.75}, {}),
            ("distinct", {"dedup": 0.2}, {}),
            ("coverage", {"coverage": 0.5}, {}),
            ("tight", {}, {"pace": 8}),
            ("level", {}, {"level": 3}),
            ("margin", {}, {"margin": 15}),
        ]:
            if label != "primary" and species == "other":
                continue
            v = measure(
                process(g, **a),
                b,
                f"natural{half}" if species == "all" and label == "primary" else None,
            )
            result[label] = v
            t = v["turns"]
            d = v["overlaps"]
            diff = t["outcomes"].get("continued", {}).get("diff", [])
            if label == "primary" or species == "all":
                print(
                    species,
                    label,
                    t["matched"],
                    t["contributors"],
                    np.round(diff, 3),
                    d["all"],
                    round(d.get("central", 0), 3),
                    round(v["positions"].get("near_fraction", 0), 3),
                )
        out[species] = result
    save(HERE / f"part{half}.json", out)


def shifted(items, rng=None):
    turns, duets = collect(items, rng=rng)
    x = groups(turns)
    a = contributor_means(duets, False)
    b = contributor_means(duets)
    c = np.mean([v[0, 0] - v[1, 0] for v in x.values()]) if x else np.nan
    return [
        len(x),
        c,
        len(a),
        a[:, 1].mean() if len(a) else np.nan,
        np.mean(b[:, 1] - b[:, 0]) if len(b) else np.nan,
    ]
