"""Freeze muted labels and join overlapping views before any acoustic scoring."""

import csv
import hashlib
from collections import Counter
from functools import lru_cache

from detail import HERE, HZ, digest, events, sections
from screen import marks, second

# isort: split
from landmarks import events as earlier
from touch import by, merge

LOCK = {
    "D": (
        "7917c7b2fda52aaf2865a3b5432c3cdff229a1680e8bd43b59b46f0169c31631",
        "38145267ba70fc5992ef463e982e79e0728d9541268de744d742ca691f982e42",
    ),
    "P": (
        "2859d6f13676342536bbf79ca3df818c3d9c25f63f2d0673266774904f3d4b42",
        "eca8c6d4183637872f1519dd4de602044e1e571744ce0318073d073eca7485b0",
    ),
}


def intervals(r, text):
    v = set()
    for pair in text.split(",") if text != "-" else []:
        a, b = map(int, pair.split("-"))
        assert 1 <= a <= b <= r["n"]
        v.update(range(round(r["a"] * HZ) + a - 1, round(r["a"] * HZ) + b))
    return v


def spans(times):
    out = []
    for i in sorted(times):
        if out and i / HZ == out[-1][1]:
            out[-1][1] = (i + 1) / HZ
        else:
            out.append([i / HZ, (i + 1) / HZ])
    return out


@lru_cache
def originals():
    return {(i, r["no"]): r for i, g in enumerate([marks(), second()], 1) for r in g}


def read(tag):
    p = HERE / f"observe-{tag.lower()}.tsv"
    g = events(tag)
    assert digest(g) == LOCK[tag][0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == LOCK[tag][1]
    rows = list(csv.DictReader(p.read_text().splitlines(), delimiter="\t"))
    out = []
    for r, w in zip(g, rows, strict=True):
        assert r["seq"] == int(w["seq"]) and w["flag"] in ("F", "-", "E")
        v = originals()[r["deck"], r["no"]]
        assert r["key"] == v["key"]
        active = intervals(r, w["active"])
        inactive = intervals(r, w["inactive"])
        assert not active & inactive
        obs = []
        for t in w["marks"].split(","):
            if t == "N":
                assert w["marks"] == "N"
                continue
            assert t[0] in "ITO"
            s = intervals(r, t[1:])
            a, b = min(s) / HZ, (max(s) + 1) / HZ
            if t[0] == "I":
                assert len(s) >= 2 and s <= active
                assert r["a"] < a < b < r["a"] + r["n"] / HZ
            obs.append(
                {
                    "on": a,
                    "off": b,
                    "grade": t[0],
                    "seq": r["seq"],
                    "item": w["flag"] == "F",
                }
            )
        out.append(
            r
            | {
                "uploader": v["uploader"],
                "clip": v["clip"],
                "observed": obs,
                "active": active,
                "inactive": inactive,
                "edit": w["flag"] == "E",
            }
        )
    return out


def clips(g):
    out = []
    for u in by(g, "key").values():
        active = set.union(*(r["active"] for r in u))
        inactive = set.union(*(r["inactive"] for r in u))
        z = merge([v for r in u for v in r["observed"]])
        for q in z:
            src = [r for r in u if r["seq"] in q["seqs"]]
            assert len({r["section"] for r in src}) == 1
            a, b = q["on"], q["off"]
            q["lo"], q["hi"] = src[0]["lo"], src[0]["hi"]
            q["complete"] = any(r["a"] < a - 0.01 for r in src) and any(
                r["a"] + r["n"] / HZ > b + 0.01 for r in src
            )
            q["edited"] = any(r["edit"] for r in src)
            q["eligible"] = (
                q["complete"]
                and not q["edited"]
                and min(a - q["lo"], q["hi"] - b) >= 0.35
            )
            q["gap"] = min(
                [max(a - t["off"], t["on"] - b) for t in z if t is not q] + [99]
            )
        fields = ("deck", "no", "kind", "key", "clip", "uploader")
        out.append(
            {k: u[0][k] for k in fields}
            | {
                "active": spans(active - inactive),
                "inactive": spans(inactive - active),
                "conflict": len(active & inactive),
                "touch": z,
            }
        )
    return out


def tally(tag):
    g = read(tag)
    h = clips(g)
    allv = [q for r in h for q in r["touch"]]
    sel = [r for r in h if any(q["grade"] == "I" and q["eligible"] for q in r["touch"])]
    rows = [r for r in sections().values() if r["kind"] == tag]
    old = earlier()
    assert all(
        p["key"] != r["key"]
        or p["a"] >= r["a"] + r["n"] / 2
        or p["a"] + p["n"] / HZ <= r["a"]
        for r in rows
        for p in old
    )
    total = {
        (r["key"], k)
        for r in g
        for k in range(round(HZ * r["a"]), round(HZ * r["a"]) + r["n"])
    }
    return {
        "sections": len(rows),
        "screen_clips": len(by(rows, "key")),
        "screen_seconds": sum(v["n"] for v in rows) / 2,
        "candidates": len(g),
        "frames": sum(r["n"] for r in g),
        "seconds": len(total) / HZ,
        "clips": len(h),
        "uploaders": len(by(h, "uploader")),
        "grade": dict(
            Counter(r["observed"][0]["grade"] if r["observed"] else "N" for r in g)
        ),
        "merged": dict(Counter(q["grade"] for q in allv)),
        "eligible": dict(Counter(q["grade"] for q in allv if q["eligible"])),
        "insertion_clips": len(sel),
        "insertion_uploaders": len(by(sel, "uploader")),
        "possible_objects": sum(q["grade"] == "I" and q["item"] for q in allv),
        "label_overlap_seconds": sum(r["conflict"] for r in h) / HZ,
        "seconds_marked": {
            k: sum(b - a for r in h for a, b in r[k]) for k in ("active", "inactive")
        },
        "checksums": LOCK[tag],
    }
