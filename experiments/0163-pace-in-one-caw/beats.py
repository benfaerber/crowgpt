"""One vote per recordist, then recording, then equal-length pair and position."""

import json
import pickle
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0160-rhythm-across-pauses"))
from order import summary
from sequences import groups, load, scan, stable


def named():
    files = defaultdict(list)
    rows = pickle.loads(
        (
            scan.DATA / "experiments/0147-how-early-is-count-predictable/sequences.pkl"
        ).read_bytes()
    )
    for r in rows:
        if r["group"] != "named":
            continue
        bird, date, site, device = r["rid"]
        a, b = r["spans"].T
        if np.max(np.diff(a)) > 150:
            continue
        files[bird, site, device].append(
            {
                "a": a,
                "b": b,
                "n": len(a),
                "w6": r["w6"],
                "level": r["levels"],
                "date": date,
            }
        )
    return [{"who": k[0], "rid": k, "series": v} for k, v in files.items()]


def pairs(f, restriction):
    by = defaultdict(list)
    for r in f["series"]:
        if r["n"] >= 3:
            by[r["n"]].append(r)
    for group in by.values():
        for x, y in combinations(group, 2):
            if "date" in x and x["date"] == y["date"]:
                continue
            if restriction == "clean" and not (x["clean"] and y["clean"]):
                continue
            if restriction == "stable" and not stable(x, y):
                continue
            if restriction == "level" and abs(x["level"][0] - y["level"][0]) > 1:
                continue
            if restriction == "long" and x["n"] < 5:
                continue
            if restriction == "wide" and abs(x["w6"][0] - y["w6"][0]) < 5:
                continue
            yield x, y


def difference(x, y):
    a = x["a"] - y["a"]
    b = x["b"] - y["b"]
    d = {
        "onset": np.diff(a),
        "mid": np.diff((a + b) / 2),
        "gap": a[1:] - b[:-1],
        "width": x["w6"] - y["w6"],
        "duration": b - a,
        "level": x["level"] - y["level"],
        "offset": np.diff(b),
    }
    if "rise" in x:
        d["rise"] = np.diff(x["rise"] - y["rise"])
    return d


def agree(x, y):
    return np.mean(0.5 + 0.5 * np.sign(x) * np.sign(y))


def opening(d):
    w = d["width"][0]
    metrics = {
        q: agree(w, v[0])
        for q, v in d.items()
        if q not in ("width", "level", "duration")
    }
    metrics.update(
        second=agree(w, d["onset"][1]),
        second_gap=agree(w, d["gap"][1]),
        duration=agree(d["duration"][0], d["onset"][0]),
        level=agree(d["level"][0], d["onset"][0]),
        second_width=agree(d["width"][1], d["onset"][0]),
        third_width=agree(d["width"][2], d["onset"][0]),
        third_interval=agree(w, d["onset"][2]) if len(d["onset"]) >= 3 else None,
        difference_ms=10 * np.sign(w) * d["onset"][0],
        width_ms=10 * abs(w),
        gap_ms=10 * np.sign(w) * d["gap"][0],
    )
    return metrics


def interior(d):
    metrics = {}
    w = d["width"][1:-1]
    for name in ("onset", "mid", "offset", "rise", "gap"):
        if name not in d:
            continue
        v = d[name]
        before = agree(w, v[:-1])
        after = agree(w, v[1:])
        metrics[name + "_before"] = before
        metrics[name + "_after"] = after
        metrics[name + "_delta"] = after - before
        metrics[name + "_ms"] = 10 * np.mean(np.sign(w) * np.diff(v))
    if len(w) >= 3:
        metrics["remote_before"] = agree(w[1:-1], d["onset"][:-3])
        metrics["remote_after"] = agree(w[1:-1], d["onset"][3:])
    return metrics


def evaluate(files, analysis, restriction="all"):
    store = defaultdict(list)
    for f in files:
        g = defaultdict(list)
        for x, y in pairs(f, restriction):
            for k, v in analysis(difference(x, y)).items():
                if v is not None:
                    g[k].append(v)
        for k, v in g.items():
            store[k].append((f["who"], len(v), [np.mean(v)]))
    return {k: summary(v) for k, v in store.items()}


def compute(here, analysis):
    data = dict(groups(load()))
    data["named"] = named()
    out = {}
    for tag, files in data.items():
        checks = ["all"]
        if tag in ("train", "test"):
            checks += ["clean", "stable", "level", "long", "wide"]
        if tag == "named":
            checks += ["level", "wide"]
        for check in checks:
            a = evaluate(files, analysis, check)
            if not a:
                continue
            out[tag + "_" + check] = a
            key = "onset" if analysis == opening else "onset_delta"
            names = (
                [
                    "second",
                    "gap",
                    "mid",
                    "duration",
                    "second_width",
                    "third_width",
                    "level",
                ]
                if analysis == opening
                else [
                    "onset_before",
                    "onset_after",
                    "mid_delta",
                    "gap_delta",
                    "offset_delta",
                ]
            )
            print(
                tag,
                check,
                a[key]["people"],
                a[key]["pairs"],
                np.round(a[key]["delta"], 3),
                np.round([a[n]["delta"][0] for n in names], 3),
            )
    (here / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )
