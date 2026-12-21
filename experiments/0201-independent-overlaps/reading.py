"""Freeze and score visual readings separately from the source key."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0196-before-the-next-beat"))
from early import F, refs, save, series

OUT = F.DATA / "experiments" / HERE.name
__all__ = ["save"]


def read():
    path = HERE / "marks.txt"
    assert (
        hashlib.sha256(path.read_bytes()).hexdigest()
        == "d821ed5b35f596ebbfcc134db332f38163c528e3098c33022c822615942821bb"
    )
    keys = json.loads((OUT / "key.json").read_text())
    result = []
    for line in path.read_text().splitlines():
        name, q, x, y = line.split()
        row = keys[name]

        def starts(value):
            return list(map(int, value.split(","))) if value != "-" else []

        a, b = starts(x), starts(y)
        assert sorted(set(a)) == a and sorted(set(b)) == b
        assert (q in ["W", "C"]) == bool(b)
        assert not b or a[0] <= b[0]
        assert not a + b or max(a + b) < row["end"] + 2, (name, row["end"])
        result.append(dict(name=name, quality=q, x=a, y=b, **row))
    assert len(result) == len(keys) == len({r["name"] for r in result}) == 127
    return result


def risk(r, margin=10):
    if not r["y"]:
        return
    b = r["y"][0]
    t = r["x"]
    k = sum(u < b for u in t)
    if k < 2:
        return
    cycle = t[k - 1] - t[k - 2]
    gap = b - t[k - 1]
    if not 30 <= cycle <= 110 or not margin <= gap <= cycle - margin:
        return
    if r["end"] - t[k - 1] < 120:
        return
    nxt = t[k] - t[k - 1] if len(t) > k and t[k] - t[k - 1] <= 120 else None
    return {
        "name": r["name"],
        "quality": r["quality"],
        "k": k,
        "pace": cycle,
        "elapsed": gap,
        "next_a": nxt,
        "residual": None if not nxt else 10 * (nxt - cycle),
    }


def audit(r):
    k = r["k"]
    truth = len(r["a"]) > k
    prefix = len(r["x"]) >= k and all(
        abs(t - u) <= 10 for t, u in zip(r["x"][:k], r["a"][:k])
    )
    valid = bool(
        prefix
        and r["y"]
        and abs(r["y"][0] - r["b"][0]) <= 10
        and sum(t < r["y"][0] for t in r["x"]) == k
    )
    nxt = bool(len(r["x"]) > k and (r["x"][k] - r["x"][k - 1]) <= 120)
    recovered = bool(
        valid
        and (
            (not truth and not nxt)
            or (truth and nxt and abs(r["x"][k] - r["a"][k]) <= 10)
        )
    )
    return {
        "name": r["name"],
        "quality": r["quality"],
        "truth": truth,
        "valid": valid,
        "nxt": nxt,
        "recovered": recovered,
        "risk": risk(r) is not None,
    }


def controls(allrows, q):
    solo = [t for t in allrows if t["kind"] == "solo"]
    g = [audit(t) for t in allrows if t["kind"] == "mix"]
    result = {"solos": len(solo), "false": sum(t["quality"] in q for t in solo)}
    for val in [True, False]:
        subs = [t for t in g if t["truth"] == val]
        seen = [t for t in subs if t["quality"] in q]
        valid = [t for t in seen if t["valid"]]
        result["continuing" if val else "ending"] = {
            "n": len(subs),
            "seen": len(seen),
            "valid": len(valid),
            "correct": sum(t["recovered"] for t in valid),
            "analyzed": sum(t["risk"] for t in seen),
            "analyzed_correct": sum(t["risk"] and t["recovered"] for t in seen),
        }
    return result


def natural(rows):
    first, extra, _ = series()
    clips = [r for r in rows if r["kind"] == "real"]
    out = {}
    for margin in (10, 6, 15):
        g = []
        for r in clips:
            z = risk(r, margin)
            if z is None:
                continue
            baseline = []
            for name in r["birds"]:
                w = refs(z | {"bird": name, "date": r["date"]}, first + extra)
                if w:
                    baseline.append(w)
            if baseline:
                z["reference"] = np.mean(
                    [q["continue_bounds"] for q in baseline], axis=0
                ).tolist()
            z["members"] = len(baseline)
            g.append(z)
        for lab, accept in [("clear", "C"), ("all", "CW")]:
            rows = [t for t in g if t["quality"] in accept]
            vals = [q["residual"] for q in rows if q["next_a"]]
            full = [q for q in rows if q["members"] == 2]
            stat = {
                "n": len(rows),
                "next_a": len(vals),
                "within100": sum(abs(t) <= 100 for t in vals),
                "residual_ms": vals,
                "two_refs": len(full),
                "continued_two_refs": sum(bool(q["next_a"]) for q in full),
            }
            if full:
                stat["solo_bounds"] = np.mean(
                    [t["reference"] for t in full], axis=0
                ).tolist()
            out[lab + str(margin)] = stat
        if margin == 10:
            out["cases"] = g
    return out
