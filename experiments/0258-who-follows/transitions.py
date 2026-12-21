"""Timing of adjacent reported exchanges, keeping all omitted rows as barriers."""

import itertools
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0256-independent-sequences"))
from subjects import by, save, sessions, trains

__all__ = ["HERE", "by", "episodes", "inventory", "save", "switches", "trains"]


def episodes(h, strict=False, single_group=True):
    eligible = {v[0]["file"] for v in sessions(h, strict, single_group)}
    for key, v in by(h, "file").items():
        if key not in eligible:
            continue
        full = sorted(v, key=lambda r: r["onset"])
        # Require a single timeline. Even a flagged, intervening sequence
        # blocks adjacency. A possible bout spanning two others is flagged.
        ends = np.maximum.accumulate([r["end"] for r in full])
        yield full, ends


def switches(h, strict=False, single_group=True):
    g = []
    for v, ends in episodes(h, strict, single_group):
        for k, (a, b) in enumerate(itertools.pairwise(v)):
            if a["issues"] or b["issues"]:
                continue
            i, j = a["bird"], b["bird"]
            if i == j:
                continue
            gap = b["onset"] - a["end"]
            # A collision with a third marked sequence can make both
            # the timing and the identified order ambiguous.
            ok = (k == 0 or ends[k - 1] <= a["onset"]) and (
                k + 2 == len(v) or b["end"] <= v[k + 2]["onset"]
            )
            g.append(
                {
                    "file": a["file"],
                    "date": a["date"],
                    "pair": tuple(sorted((i, j))),
                    "ij": (i, j),
                    "sign": 1 if i < j else -1,
                    "gap": gap,
                    "safe": ok and gap >= -1e-8,
                    "pre": a,
                    "post": b,
                    "k": k,
                    "size": a["size"],
                    "pair_only": len(by(v, "bird")) == 2,
                    "n_next": sum(r["bird"] == j and not r["issues"] for r in v),
                    "n_prev": sum(r["bird"] == i and not r["issues"] for r in v),
                }
            )
    return g


def inventory(v):
    valid = [r for r in v if r["safe"]]
    return {
        "files": len(by(v, "file")),
        "days": len(by(v, "date")),
        "pairs": len(by(v, "pair")),
        "switches": len(v),
        "overlap": sum(r["gap"] < -1e-8 for r in v),
        "safe": len(valid),
        "near_zero": sum(r["gap"] < 0.000001 for r in valid),
        "cumulative": {
            str(t): sum(r["gap"] <= t + 1e-8 for r in valid)
            for t in [0.1, 0.3, 0.5, 1, 2, 5, 10, 30, 60]
        },
    }
