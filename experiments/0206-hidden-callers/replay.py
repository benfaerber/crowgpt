"""Collect nonoverlapping acoustic events from different stereo positions."""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0205-unmixed-duets"))
from mixture import F, save, stereo

# isort: split
from beat import rows, runs, sequences
from catalog import INPUT, read

OUT = F.DATA / "experiments" / HERE.name
__all__ = ["save"]


def clean(r):
    u, v = list(sequences(r))
    for side, s in enumerate([u, v]):
        other = r["streams"][1 - side]["spans"]
        lookup = {s[0]: s for s in r["streams"][side]["spans"]}
        g = []
        for a in runs(s):
            onset = a[0]
            end = lookup[a[-1]][1]
            if any(x < end + 50 and y > onset - 50 for x, y, *_ in other):
                continue
            if onset < 25 or end + 25 > r["end"]:
                continue
            g.append(
                {
                    "start": onset,
                    "end": end,
                    "a": a,
                    "spans": [lookup[t] for t in a],
                    "side": side,
                }
            )
        yield g


def eligible(half):
    out = [r for extra in [False, True] for r in rows(half, extra)]
    key = json.loads((OUT.parent / "0201-independent-overlaps/key.json").read_text())
    skip = {q["id"] for q in key.values()} | {q.get("other") for q in key.values()}
    return [r for r in out if r["id"] not in skip]


def match(half):
    rng = np.random.default_rng(206 + half)
    result = []
    for r in eligible(half):
        u, v = clean(r)
        if u and v:
            a, b = u[rng.integers(len(u))], v[rng.integers(len(v))]
            if rng.integers(2):
                a, b = b, a
            result.append((r, a, b, float(rng.uniform(0, 1 / 6))))
    return result


def sound(r):
    return stereo(read(INPUT / f"{r['id']}.pkl"))


if __name__ == "__main__":
    from collections import Counter

    for h in range(2):
        g = match(h)
        print(
            h,
            len(g),
            len({r["who"] for r, *_ in g}),
            Counter(r["species"] for r, *_ in g),
        )
        print(sum(len(u) * len(v) for r in eligible(h) for u, v in [list(clean(r))]))
