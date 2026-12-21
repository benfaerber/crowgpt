"""Repeat the paired video check after inspecting the two muted windows."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "0156-solo-and-exchange")
)
from common import METRICS, interval
from sheets import HERE, OUT, candidates


def describe(rows):
    sub = defaultdict(list)
    for who, diff in rows:
        sub[who].append(diff)
    if not sub:
        return {"n": 0}
    v = np.array([np.mean(g, axis=0) for g in sub.values()])
    x = v[:, 0]
    return {
        "n": len(rows),
        "uploaders": len(sub),
        "delta": {key: interval(d) for key, d in zip(METRICS, v.T)},
        "median": float(np.median(x)),
        "higher": int(sum(x > 0)),
        "drop_one": [
            float(min((x.sum() - x) / (len(x) - 1))),
            float(max((x.sum() - x) / (len(x) - 1))),
        ]
        if len(x) > 1
        else None,
    }


def main():
    from sounds import windows

    accepted = json.loads((HERE / "audio_review.json").read_text())
    repeated = Counter(i for n, (i, j, r) in enumerate(windows(), 1) if n in accepted)
    rows = json.loads((OUT / "observations.json").read_text())
    pairs = list(candidates(rows))
    review = json.loads((HERE / "review.json").read_text())
    tracks = json.loads((OUT / "tracks.json").read_text())
    assert len(pairs) == len(review) == len(tracks) == 66
    by_clip = defaultdict(lambda: [[], []])
    for r in rows:
        if r["condition"] is not None:
            by_clip[r["rid"]][r["condition"]].append(r["values"])
    categories = Counter()
    results = defaultdict(list)
    for i, ((a, b), v, m) in enumerate(zip(pairs, review, tracks), 1):
        sign = b["condition"] - a["condition"]
        diff = sign * (np.array(b["values"]) - a["values"])
        x, y = by_clip[a["rid"]]
        all_diff = np.mean(y, 0) - np.mean(x, 0)
        group = (
            "same"
            if v == 3
            else "uncertain"
            if v == 0
            else "reframe"
            if abs(v) == 2
            else "stable"
        )
        categories[group] += 1
        gap = b["start"] - a["stop"]
        ok = sign == v
        clean = m["common"] and not m["cut"] and m["travel"] < 0.4
        likely = a["covered"] and b["covered"]
        quiet = likely and max(a["crowd"], b["crowd"]) < 0.583
        results["all_windows"].append((a["who"], all_diff))
        results["all_" + group].append((a["who"], all_diff))
        for k, keep in [
            ("nearest", True),
            ("gain", sign > 0),
            ("loss", sign < 0),
            ("nonoverlap", gap >= 0),
            ("persistent", clean),
            ("covered", likely),
            ("low_crowd", quiet),
            ("review", ok),
            ("review_corvid", ok and i != 46),
            ("review_track", ok and clean),
            ("review_low", ok and quiet),
            ("review_gain", ok and sign > 0),
            ("review_loss", ok and sign < 0),
            ("framing_or_group", abs(v) in (1, 2) and np.sign(v) == sign),
            ("review_repeated", ok and repeated[i] == 2),
            ("review_short", ok and 0 <= gap <= 8),
            ("review_covered", ok and likely),
        ]:
            if keep:
                results[k].append((a["who"], diff))
    out = {
        "review": categories,
        "analysis": {key: describe(sub) for key, sub in results.items()},
    }
    for key, r in out["analysis"].items():
        print(
            key, r["n"], r["uploaders"], np.round(r["delta"]["shape"], 3), r["higher"]
        )
    (HERE / "audit.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
