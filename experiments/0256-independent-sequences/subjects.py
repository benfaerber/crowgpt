"""Recover individual sequences without assuming sequence numbers are global."""

import csv
import hashlib
import itertools
import os
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = Path(os.environ.get("DATA_DIR", ROOT / "data"))
OUT = DATA / "experiments" / HERE.name
HASH = {
    "sequences.csv": "1767a98b5dbe672ed7f73edb37bab6a03e868929706b59e472b140ebd1a84807",
    "demographics.csv": "106ac824f754b22c039ebae76db1af35341de20207e2376928e7384683f3b17c",
}
sys.path.insert(0, str(HERE.parent / "0236-marked-american-crows"))
from marked import Run, by, save

# isort: split
sys.path.insert(0, str(HERE.parent / "0239-voice-and-gesture"))
from paired import bootstrap, flips, paired_stats

__all__ = [
    "DATA",
    "HASH",
    "HERE",
    "OUT",
    "Run",
    "bootstrap",
    "by",
    "call_table",
    "flips",
    "group_stats",
    "inventory",
    "paired_stats",
    "save",
    "sessions",
    "trains",
]


def load_csv(name):
    p = OUT / name
    assert hashlib.sha256(p.read_bytes()).hexdigest() == HASH[name]
    with p.open(encoding="utf8", newline="") as f:
        return [{k.strip(): v.strip() for k, v in r.items()} for r in csv.DictReader(f)]


def call_table():
    h = load_csv("demographics.csv")
    dem = {r["name"]: r for r in h}
    g = load_csv("sequences.csv")
    assert len(g) == 13308 and len(h) == len(dem) == 33
    # These replacements are local integer indices, not acoustic predictions.
    levels = {
        k: {s: i for i, s in enumerate(sorted(by(g, k)))}
        for k in ["filename", "individual", "Group"]
    }
    z = []
    for r in g:
        p = dem[r["individual"]]
        assert r["Population"].lower() == p["population"]
        t, u, w = (round(float(r[k]) * 1e6) for k in ["onset", "offset", "duration"])
        assert 0 <= t < u and u - t == w and r["sequence_complete"] in ("y", "n")
        z.append(
            {
                "file": levels["filename"][r["filename"]],
                "bird": levels["individual"][r["individual"]],
                "seq": int(r["sequence_id"]),
                "group": levels["Group"][r["Group"]],
                "size": int(r["Groupsize"]),
                "date": datetime.strptime(r["date"], "%d.%m.%y").date().toordinal(),
                "population": p["population"],
                "species": p["species"],
                "sex": p["sex"],
                "complete": r["sequence_complete"] == "y",
                "comment": bool(r["comment"]),
                "correction": bool(r["correction"]),
                "t": t,
                "u": u,
                "w": w,
                "n": int(r["length"]),
            }
        )
    return z


def inventory(g):
    return {s: len(by(g, s)) for s in ["bird", "date", "file", "group"]} | {
        "calls": len(g)
    }


def group_stats(v):
    out = inventory(v)
    out.update(
        sequences=len(v),
        calls=sum(len(r["on"]) for r in v),
        multis=sum(len(r["on"]) >= 2 for r in v),
        three_plus=sum(len(r["on"]) >= 3 for r in v),
        seconds=sum(np.sum(r["duration"]) for r in v),
    )
    return out


def flags(v):
    a = []
    if len(v) != v[0]["n"] or len(by(v, "n")) > 1:
        a.append("count")
    if not all(r["complete"] for r in v):
        a.append("incomplete")
    if any(r["comment"] or r["correction"] for r in v):
        a.append("warning")
    if any(len(by(v, k)) > 1 for k in ("date", "group", "size", "population")):
        a.append("ambiguous")
    if any(not 60000 <= r["w"] <= 2000000 for r in v):
        a.append("duration")
    q = [r["t"] - l["u"] for l, r in itertools.pairwise(v)]
    if any(gg < 0 for gg in q):
        a.append("overlap")
    if any(gg > 1000000 for gg in q):
        a.append("pause")
    return a


def group(v):
    q = sorted(v, key=lambda r: r["t"])
    a = flags(q)
    r = q[0]
    on = np.array([x["t"] for x in q]) / 1e6
    off = np.array([x["u"] for x in q]) / 1e6
    return {
        k: r[k]
        for k in (
            "file",
            "bird",
            "date",
            "population",
            "species",
            "sex",
            "group",
            "size",
            "seq",
            "n",
        )
    } | {
        "issues": a,
        "on": on,
        "off": off,
        "onset": on[0],
        "end": off[-1],
        "duration": off - on,
        "ioi": np.diff(on),
        "gap": on[1:] - off[:-1],
    }


def trains(calls=None, population=None, keep_issues=False):
    if calls is None:
        calls = call_table()
    if population:
        calls = [r for r in calls if r["population"] == population]
    h = [group(v) for v in by(calls, "file", "bird", "seq").values()]
    # Another sequence attributed to this same bird cannot contain one of
    # its calls. Mark both sides of an inconsistent pairing.
    for v in by(h, "file", "bird").values():
        z = sorted(v, key=lambda r: r["onset"])
        for i, r in enumerate(z):
            for s in z[i + 1 :]:
                if s["onset"] >= r["end"]:
                    break
                for q in (r, s):
                    if "own_conflict" not in q["issues"]:
                        q["issues"].append("own_conflict")
    return h if keep_issues else [r for r in h if not r["issues"]]


def sessions(h, strict=True, single_group=True):
    for g in by(h, "file").values():
        if len(by(g, "date")) != 1 or len(by(g, "population")) != 1:
            continue
        if single_group and len(by(g, "group", "size")) != 1:
            continue
        if strict and any(r["issues"] for r in g):
            continue
        v = [r for r in g if not r["issues"]]
        if len(by(v, "bird")) < 2:
            continue
        if single_group and len(by(v, "bird")) > v[0]["size"]:
            continue
        yield sorted(v, key=lambda r: r["onset"])


def report(g):
    fields = ["file", "bird", "seq"]
    result = {
        "raw": inventory(g),
        "incomplete": sum(not r["complete"] for r in g),
        "warnings": sum(r["comment"] or r["correction"] for r in g),
        "duplicate_times": len(g) - len(by(g, "file", "t", "u")),
        "species": dict(Counter(v[0]["species"] for v in by(g, "bird").values())),
    }
    for name, key in [("without_bird", ["file", "seq"]), ("with_bird", fields)]:
        b = by(g, *key)
        result[name] = {
            "unique": len(b),
            "multiple_birds": sum(len(by(v, "bird")) > 1 for v in b.values()),
            "count_agrees": sum(len(v) == v[0]["n"] for v in b.values()),
            "multinote": len(by([r for r in g if r["n"] >= 2], *key)),
        }
    f = by(g, "file")
    result["multi_bird_files"] = sum(len(by(v, "bird")) > 1 for v in f.values())
    result["multiple_values_per_file"] = {
        k: sum(len(by(v, k)) > 1 for v in f.values())
        for k in ("date", "population", "size", "group")
    }
    h = trains(g, keep_issues=True)
    result["issues"] = dict(Counter(s for r in h for s in r["issues"]))
    z = [r for r in h if not r["issues"]]
    result["retained"] = group_stats(z)
    for name, strict, single in [
        ("shared_strict", True, True),
        ("shared_clean_sequences", False, True),
        ("shared_any_group", True, False),
    ]:
        sets = list(sessions(h, strict, single))
        v = list(itertools.chain.from_iterable(sets))
        stats = group_stats(v)
        stats["multi_bird_dates"] = len(by(v, "date"))
        result[name] = stats
    return result
