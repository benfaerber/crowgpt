"""Look for excess slowing at the very end, beyond a linear trend."""

import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0138-caw-endings"))
from endings import aggregate, records, summary, trains
from scan import DATA


def grouped(rows):
    who, parts = zip(*rows)
    res = {"n_sequences": len(rows)}
    for k in parts[0]:
        v = aggregate(who, [r[k] for r in parts])
        res[k] = summary(v, 0.5 if k == "last_longer" else 0)
    return res


def calculate(seq):
    delta = np.diff(seq) * 10
    last = delta[-1] - delta[-2]
    prev = (delta[-2] - delta[0]) / (len(delta) - 2)
    return {
        "last": last,
        "previous": prev,
        "excess": last - prev,
        "excess_relative": (last - prev) / delta.mean(),
        "last_longer": 0.5 + 0.5 * np.sign(last),
    }


def analyze():
    groups = defaultdict(list)
    timing = defaultdict(list)
    for r in records(1):
        for t in trains(r):
            x = t.x
            if len(x) < 4:
                continue
            if len(x) <= 8:
                timing[len(x)].append((t.who, np.diff(x[:, 0]) * 10))
            if len(x) < 5:
                continue
            for tag, mark in [
                ("all", x[:, 0]),
                ("peak", x[:, 2]),
                ("middle", x[:, :2].mean(1)),
            ]:
                groups[tag].append((t.who, calculate(mark)))
            groups["length" + str(min(len(x), 8))].append((t.who, calculate(x[:, 0])))
            if t.similar and t.regular:
                groups["regular"].append((t.who, calculate(x[:, 0])))
    result = {}
    for n, rows in timing.items():
        who, values = zip(*rows)
        result[n] = {
            "n": len(rows),
            "intervals": [float(aggregate(who, z).mean()) for z in zip(*values)],
        }
    return {"profiles": result, "changes": {k: grouped(v) for k, v in groups.items()}}


def named():
    with (DATA / "experiments" / "0139-named-crows" / "features.pkl").open("rb") as f:
        rows = pickle.load(f)
    out = {}
    for kind, count in [("contact", 3), ("appropriation", 4), ("reporting", 5)]:
        subset = [r for r in rows if r["kind"] == kind and len(r["spans"]) == count]
        marks = [np.array(r["spans"])[:, 0] for r in subset]
        birds = [r["bird"] for r in subset]
        days = [r["date"] for r in subset]
        intervals = np.array([np.diff(t) * 10 for t in marks])
        changes = np.diff(intervals)[:, -1]
        out[kind] = {
            "n": len(subset),
            "intervals": [float(aggregate(birds, v).mean()) for v in intervals.T],
            "by_bird": summary(aggregate(birds, changes)),
            "by_day": summary(aggregate(days, changes)),
            "fraction": summary(aggregate(birds, 0.5 + 0.5 * np.sign(changes)), 0.5),
        }
        if count == 5:
            out[kind]["excess"] = grouped(
                [(b, calculate(t)) for b, t in zip(birds, marks)]
            )
    return out


if __name__ == "__main__":
    obj = {"american": analyze(), "named": named()}
    (HERE / "results.json").write_text(
        json.dumps(obj, indent=2, allow_nan=False) + "\n"
    )
    print(obj["american"]["profiles"])
    print(obj["american"]["changes"]["all"])
    for k, v in obj["named"].items():
        print(k, v["n"], v["intervals"], v["fraction"]["mean"])
