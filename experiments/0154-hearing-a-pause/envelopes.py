"""Separate loudness, sound shape and changes within tempo-matched pulses."""

import json
import pickle
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0153-sound-before-silence"))
from measure import LEVEL, OUT, PULSE, scan
from models import aggregate, blocks, loss, predict, summary, train_model, weights


def windows(group, rid, t, x):
    by_file = defaultdict(list)
    for i in np.flatnonzero(group == "test"):
        by_file[rid[i]].append(i)
    strong = np.zeros(len(t), bool)
    for name, ids in by_file.items():
        d = pickle.loads((scan.OUT / f"{name}.pkl").read_bytes())["det"]
        tt = t[ids]
        times = np.column_stack([tt - x[ids, 1] - x[ids, 8], tt - x[ids, 8], tt]) + 9
        hit = np.zeros_like(times, bool)
        for a, b, p in d:
            if p >= 0.8:
                hit |= (times >= a * 100) & (times < b * 100)
        strong[ids] = hit.all(1)
    return strong


def pairs(rid, who, x, y, idx, tol=5):
    pools = defaultdict(list)
    for i in np.flatnonzero(idx & (x[:, 0] < 10)):
        pools[rid[i], x[i, 0]].append(i)
    left = []
    right = []
    cells = []
    people = []
    for cell, ids in enumerate(pools.values()):
        a, b = np.array(ids)[y[ids]], np.array(ids)[~y[ids]]
        if not len(a) or not len(b):
            continue
        keep = (abs(x[a, None, 1] - x[b, 1]) <= tol) & (
            abs(x[a, None, 8] - x[b, 8]) <= tol
        )
        u, v = np.nonzero(keep)
        if not len(u):
            continue
        cells.extend([len(people)] * len(u))
        people.append(who[ids[0]])
        left.extend(a[u])
        right.extend(b[v])

    def rates(s):
        if not len(left):
            return np.array([])
        vals = 0.5 + 0.5 * np.sign(s[left] - s[right])
        return aggregate(people, np.bincount(cells, weights=vals) / np.bincount(cells))

    return rates, {
        "pairs": len(left),
        "cells": len(people),
        "recordists": len(set(people)),
    }


def cues(z):
    out = {}
    for j, name in enumerate(LEVEL[1:], 1):
        cur = z[:, -1, j]
        prior = z[:, :-1, j].mean(1)
        for kind, val in [
            ("current", cur),
            ("earlier", prior),
            ("change", cur - prior),
            ("difference", abs(cur - prior)),
        ]:
            out[kind + "_" + name] = val
    return out


def measured(rates, s):
    v = rates(s)
    if not len(v):
        return None
    return summary(v, 0.5)


def run():
    data = pickle.loads((PULSE / "features.pkl").read_bytes())
    g, rid, who, t, x, labels, z, _ = map(np.asarray, zip(*data))
    time = np.column_stack(
        [x, x[:, 0] == 3, x[:, 0] == 4, x[:, 0] == 5, np.log(x[:, 8])]
    )
    env = blocks(time, z)["envelope"]
    z = z[:, :, 1 : len(LEVEL)].astype(float)
    last = z[:, -1]
    history = z[:, :-1].mean(1)

    def contrasts(v):
        now = v[:, -1]
        before = v[:, :-1].mean(1)
        return np.column_stack([time, now, before, now - before, abs(now - before)])

    designs = {
        "time": time,
        "all": env,
        "history": np.column_stack([time, history]),
        "current": np.column_stack([time, last]),
        "level": contrasts(z[:, :, :1]),
        "shape": contrasts(z[:, :, 1:]),
        "signed": np.column_stack([time, last, history, last - history]),
        "difference": np.column_stack([time, abs(last - history)]),
    }
    y = labels[:, 0]
    train = g == "train"
    test = g == "test"
    strong = windows(g, rid, t, x)
    cue = cues_from_trimmed(z)
    rates, count = pairs(rid, who, x, y, train)
    ranking = {key: float(rates(val).mean()) for key, val in cue.items()}
    best = max(ranking, key=lambda key: abs(ranking[key] - 0.5))
    direction = 1 if ranking[best] > 0.5 else -1
    signal = cue[best] * direction
    designs["single"] = np.column_stack([time, signal])
    pred = {
        name: predict(train_model(a[train], y[train], weights(who[train]), 0.03), a)
        for name, a in designs.items()
    }
    out = {"train": count, "ranking": ranking, "best": best, "direction": direction}
    for key, idx, j in [
        ("test", test, 0),
        ("strong", test & strong, 0),
        ("long", test, 1),
        ("loose", test, 3),
        ("recovered", g == "recovered", 0),
        ("video", g == "video", 0),
    ]:
        target = labels[:, j]
        rates, count = pairs(rid, who, x, target, idx)
        result = {
            "n": int(idx.sum()),
            "matched": count,
            "single": measured(rates, signal),
        }
        result["gain"] = {
            name: summary(
                aggregate(
                    who[idx],
                    loss(target[idx], pred["time"][idx]) - loss(target[idx], v[idx]),
                )
            )
            for name, v in pred.items()
            if name != "time"
        }
        for tol in [5, 1000]:
            rates, info = pairs(rid, who, x, target, idx, tol)
            a, b = rates(pred["all"]), rates(pred["time"])
            if len(a):
                result[str(tol)] = dict(
                    **info,
                    envelope=summary(a, 0.5),
                    time=summary(b, 0.5),
                    lift=summary(a - b),
                )
        out[key] = result
    strict = [
        r
        for r in pickle.loads((OUT / "features.pkl").read_bytes())
        if r["group"] == "test"
    ]
    tick = []
    truth = []
    who = []
    rid = []
    clean = []
    env = []
    for r in strict:
        for k in range(3, min(6, r["n"]) + 1):
            u, v = np.diff(r["spans"][k - 3 : k, 0])
            tick.append([k, u, 0, 0, 0, 0, 0, 0, v])
            env.append(r["early"][k - 3 : k])
            truth.append(k == r["n"])
            who.append(r["who"])
            rid.append(r["rid"])
            clean.append(r["clean"])
    fixed = cues(np.stack(env))[best] * direction
    for key, idx in [
        ("isolated", np.ones(len(tick), bool)),
        ("clean", np.array(clean)),
    ]:
        rates, count = pairs(
            np.array(rid), np.array(who), np.array(tick), np.array(truth), idx
        )
        out[key] = dict(**count, single=measured(rates, fixed))
    (HERE / "audit.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")
    print(best, direction, ranking[best])
    for key in [
        "test",
        "strong",
        "long",
        "loose",
        "recovered",
        "video",
        "isolated",
        "clean",
    ]:
        print(key, out[key]["single"], out[key].get("1000", {}).get("lift"), flush=True)


def cues_from_trimmed(z):
    return cues(np.pad(z, ((0, 0), (0, 0), (1, 0))))


if __name__ == "__main__":
    run()
