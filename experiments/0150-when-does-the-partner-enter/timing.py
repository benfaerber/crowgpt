"""Read fixed visual marks, join the observer key and compare same-count waits."""

import json
from collections import Counter
from itertools import combinations

import numpy as np
from display import CASES, HERE, KEY, ROWS


def classify(last, end, b, m=6):
    if b < last - m:
        return "before"
    if b > end + m:
        return "after"
    if last + m < b < end - m:
        return "during"
    return "boundary"


def marked():
    marks = json.loads((HERE / "marks.json").read_text())
    assert set(KEY) == set(marks) and len(set(KEY.values())) == 64
    for name, rid in KEY.items():
        group = next(g for g, d in CASES.items() if str(rid) in d)
        n = CASES[group][str(rid)]
        mark = marks[name]
        r = {
            "name": name,
            "rid": rid,
            "group": group,
            "expected": n,
            "date": ROWS[rid]["date"],
            "match": False,
            "quality": "unresolved",
        }
        if mark:
            a, end, b, q, note = mark
            assert sorted(set(a)) == a and a[-1] < end and b > a[0]
            r.update(
                a=a,
                end=end,
                b=b,
                n=len(a),
                match=n == len(a),
                note=note,
                quality=q,
                gap=b - end,
                pace=a[1] - a[0] if len(a) > 1 else None,
                timing=classify(a[-1], end, b),
            )
        yield r


def count(rows, key):
    return dict(sorted(Counter(str(r[key]) for r in rows).items()))


def compare(rows, cluster="date"):
    # Each eligible pair gets one vote. Resample clusters, rebuilding
    # comparisons with their bootstrap multiplicities. Ties have half credit.
    keys = sorted({r[cluster] for r in rows})
    pairs = [
        (a, b)
        for a, b in combinations(rows, 2)
        if a["n"] == b["n"] and a[cluster] != b[cluster] and a["pace"] != b["pace"]
    ]
    if not pairs:
        return {"pairs": 0}
    x, y = zip(*[(keys.index(a[cluster]), keys.index(b[cluster])) for a, b in pairs])
    votes = np.array(
        [
            0.5 + 0.5 * np.sign((a["pace"] - b["pace"]) * (a["gap"] - b["gap"]))
            for a, b in pairs
        ]
    )
    rng = np.random.default_rng(150)
    # Resampling group weights without materializing 5000 x pairs.
    num = np.zeros((len(keys), len(keys)))
    den = np.zeros_like(num)
    np.add.at(num, (x, y), votes)
    np.add.at(den, (x, y), 1)
    w = rng.multinomial(len(keys), np.full(len(keys), 1 / len(keys)), size=5000).astype(
        float
    )
    denom = ((w @ den) * w).sum(1)
    sample = (((w @ num) * w).sum(1) / np.maximum(denom, 1))[denom > 0]
    return {
        "pairs": len(votes),
        "clusters": len(keys),
        "faster_shorter_wait": float(votes.mean()),
        "interval": np.quantile(sample, [0.025, 0.975]).tolist(),
    }


def describe(rows):
    three = [r for r in rows if r["n"] >= 3 and r["b"] > r["a"][1]]
    return {
        "n": len(rows),
        "dates": len({r["date"] for r in rows}),
        "counts": count(rows, "n"),
        "timing": count(rows, "timing"),
        "eligible": len(three),
        "eligible_timing": count(three, "timing"),
        "median_gap_ms": float(np.median([r["gap"] * 10 for r in three])),
        "within_count": compare(three),
    }


def main():
    data = list(marked())
    clear = [r for r in data if r["quality"] == "clear" and r["match"]]
    all_matches = [r for r in data if r["match"]]
    out = {
        "recordings": len(data),
        "recordists": 1,
        "quality": count(data, "quality"),
        "known_clear": sum(r["expected"] > 0 and r["quality"] == "clear" for r in data),
        "matched": describe(clear),
        "including_weak": describe(all_matches),
    }
    for group in CASES:
        sub = [r for r in clear if r["group"] == group]
        out[group] = dict(selected=len(CASES[group]), **describe(sub))
    out["without_mixed_species"] = describe([r for r in clear if r["rid"] != 14933])
    out["pace_sensitivity"] = {}
    for gate in [0, 3, 6]:
        rows = [r for r in clear if r["n"] >= 3]
        pairs = [
            (a, b)
            for a, b in combinations(rows, 2)
            if a["date"] != b["date"]
            and a["n"] == b["n"]
            and abs(a["pace"] - b["pace"]) > gate
        ]
        out["pace_sensitivity"][gate] = {
            "pairs": len(pairs),
            "same_direction": sum(
                (a["pace"] - b["pace"]) * (a["gap"] - b["gap"]) > 0 for a, b in pairs
            ),
        }
    (HERE / "results.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
