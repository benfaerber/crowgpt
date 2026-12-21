"""Locate a hidden gap using four onset stamps per candidate and no interval crossing it."""

import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0160-rhythm-across-pauses"))
import itertools

from order import summary
from sequences import MAIN, OUT, consecutive, groups, load, stable


def pulse_files(pulses, limit, minimum=3):
    for who, rid, half, kind, t, v, ok in pulses:
        edges = np.r_[0, np.flatnonzero(np.diff(t) > limit) + 1, len(t)]
        seq = []
        for i, j in itertools.pairwise(edges):
            if (
                j - i < 4
                or t[i] < 151 + limit
                or np.ptp(v[i:j]) > 10
                or np.min(np.diff(t[i:j])) < 30
            ):
                continue
            seq.append(
                {
                    "i": i,
                    "n": j - i,
                    "a": t[i:j],
                    "level": v[i:j],
                    "species": ok[i:j].all(),
                }
            )
        if len(seq) >= minimum:
            group = "train" if not half else "test" if kind == MAIN else "raven"
            if kind != MAIN and not half:
                continue
            yield {"who": who, "rid": rid, "group": group, "series": seq}


def cases(f, left=0, right=0, rule="main", clock="a"):
    for x, y in zip(f["series"], f["series"][1:]):
        k = x["n"]
        if min(k, y["n"]) < 4 or not consecutive(x, y):
            continue

        def intervals(a, b, j, k=k):
            return (
                np.array(
                    [a[k - left - 1] - a[k - left - 2], b[j + right + 1] - b[j + right]]
                )
                * 10
            )

        true = intervals(x[clock], y[clock], 0)
        controls = []
        for c in f["series"]:
            if c is y or c["n"] < k + 2 + right:
                continue
            if rule == "length" and c["n"] < k + y["n"]:
                continue
            if rule == "strong" and not (
                x["species"] and y["species"] and c["species"]
            ):
                continue
            if rule == "level" and np.ptp([r["level"].mean() for r in (x, y, c)]) > 4:
                continue
            if rule == "stable" and not (
                stable(x, y) and stable(x, c) and stable(y, c)
            ):
                continue
            if rule == "clean" and not (x["clean"] and y["clean"] and c["clean"]):
                continue
            if rule == "match" and abs(np.diff(x["a"])[0] - np.diff(c["a"])[0]) > 5:
                continue
            controls.append((c, intervals(c[clock], c[clock], k)))
        if controls:
            yield x, y, true, controls


def rank(d):
    return 0.5 + 0.5 * np.sign(d)


def measure(files, left=0, right=0, rule="main", clock="a"):
    records = []
    total = 0
    for f in files:
        obs = []
        for x, y, true, controls in cases(f, left, right, rule, clock):
            a, b = true
            u, v = np.array([d for c, d in controls]).T
            s = a - b
            sham = u - v
            total += len(sham)
            obs.append(
                [
                    s,
                    sham.mean(),
                    rank(a - u).mean(),
                    rank(v - b).mean(),
                    rank(s),
                    rank(-sham).mean(),
                    0.5 * (rank(s) + rank(-sham).mean()),
                    rank(s - sham).mean(),
                ]
            )
        if obs:
            records.append((f["who"], len(obs), np.mean(obs, axis=0)))
    if not records:
        return {}
    out = summary(records)
    out["comparisons"] = total
    for k, j in [
        ("balanced", 6),
        ("pre", 2),
        ("post", 3),
        ("joint_minus_pre", 2),
        ("joint_minus_post", 3),
    ]:
        out[k] = summary(
            [
                (w, n, [v[j] if "minus" not in k else v[-1] - v[j]])
                for w, n, v in records
            ]
        )["delta"]
    return out


def main(here, masked=False):
    left = right = int(masked)
    out = {}

    def add(key, files, rule="main", clock="a", a=left, b=right):
        r = measure(files, a, b, rule, clock)
        if r:
            out[key] = r
            if r["people"] >= 15:
                print(
                    key,
                    r["people"],
                    r["pairs"],
                    np.round(r["delta"], 3),
                    np.round(r["means"][2:4] + [r["means"][6]], 3),
                )

    for name, files in groups(load()):
        add(name, files)
        if name in ["test", "common-raven"]:
            for rule in ["length", "clean", "level", "stable", "match"]:
                add(name + "_" + rule, files, rule)
            add(name + "_rise", files, clock="rise")
            if masked:
                add(name + "_omit_last", files, b=0)
                add(name + "_omit_first", files, a=0)
    pulses = pickle.loads((OUT / "pulses.pkl").read_bytes())
    for limit in [95, 120, 150]:
        sub = defaultdict(list)
        for f in pulse_files(pulses, limit):
            sub[f["group"]].append(f)
        for group, files in sub.items():
            key = f"pulse_{group}_{limit}"
            add(key, files)
            if limit == 120:
                add(key + "_strong", files, "strong")
    (here / "results.json").write_text(
        json.dumps(out, indent=2, allow_nan=False) + "\n"
    )
