"""Apply date-held-out solo classifiers to named turns within the same file."""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE.parent / t)
    for t in ["0180-unseen-named-calls", "0159-matching-the-partner"]
]
sys.path.insert(0, str(HERE.parent / "0178-tempo-and-identity"))
from identity import F, pair, save
from sheets import ROWS, examples
from validation import rule, series
from voice import patches

NECKLACE = {"02", "07", "08", "19", "22", "61"}


def describe(y, t, fixed):
    p = F.power(y)
    env = F.detect(p)[0]
    spans = []
    for start in t:
        pk = start + np.argmax(env[start : start + 28])
        low = np.flatnonzero(env[pk : pk + 50] < env[pk] - 12)
        end = (
            start + 25
            if fixed
            else min(start + 54, max(start + 14, pk + (low[0] if len(low) else 50)))
        )
        spans.append((start, min(end, len(p))))
    assert min(b - a for a, b in spans) >= 9
    feat = patches(y, spans)
    desc = F.describe(p, env, spans)
    level = np.mean([env[a:b].max() for a, b in spans])
    return feat | {
        "level": level,
        "duration": [np.diff(spans, axis=1).mean()],
        "old": desc["voice"],
    }


def extract(fixed):
    out = []
    seconds = json.loads(
        (HERE.parent / "0159-matching-the-partner/seconds.json").read_text()
    )
    for t, r in zip(seconds, examples(), strict=True):
        if t is None or r["group"] != "pair" or r["gap"] <= 6:
            continue
        y = F.load(ROWS[r["rid"]])
        a, b = r["a"][:2], [r["b"], r["b"] + t]
        out.append(
            {
                "date": r["date"],
                "key": r["name"],
                "first": r["name"] in NECKLACE,
                "gap": r["gap"],
                "opening": describe(y, a, fixed),
                "reply": describe(y, b, fixed),
            }
        )
    return out


def compare(rows, first, feat):
    dates = {r["date"] for r in rows}
    train = [r for r in pair(first) if r["date"] not in dates]
    test = []
    for r in rows:
        for side in ["opening", "reply"]:
            key = r["key"] + side
            test.append({"id": key})
            feat[key] = r[side]
    y = np.array([r["first"] for r in rows])
    change = 2 * y.astype(int) - 1
    out = {
        "n": len(rows),
        "dates": len(dates),
        "train": len(train),
        "female_first": int(y.sum()),
        "scores": {},
    }
    for k in ["spectrum", "lags", "pitch", "fundamental", "old", "duration", "level"]:
        if k == "level":
            v = np.array([[r["opening"][k], r["reply"][k]] for r in rows])
        else:
            v = rule(train, test, feat, k).reshape(-1, 2)
        right = (v[:, 0] - v[:, 1]) * change > 0
        correct = ((v[:, 0] > 0) == y) & ((v[:, 1] > 0) != y)
        g = np.array([r["gap"] for r in rows])
        out["scores"][k] = {
            "ranked": int(right.sum()),
            "both": int(correct.sum()) if k != "level" else None,
            "first": int(right[y].sum()),
            "second": int(right[~y].sum()),
            "close": [int(right[g <= 200].sum()), int(sum(g <= 200))],
        }
    return out


if __name__ == "__main__":
    first, extra, feat = series()
    out = {
        name: compare(extract(choice), first, feat)
        for name, choice in [("adaptive", False), ("fixed", True)]
    }
    save(HERE / "results.json", out)
    for k, v in out.items():
        print(
            k,
            v["n"],
            v["dates"],
            v["female_first"],
            {n: w["ranked"] for n, w in v["scores"].items()},
            v["scores"]["spectrum"],
        )
