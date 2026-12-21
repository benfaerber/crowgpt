"""Check the spectral contrast within marked birds and their comparison sounds."""

import pickle
import sys
from pathlib import Path

import numpy as np
from spectrum import fixed

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0237-begging-within-bird"))
from patches import DATA, HOP, LENGTH, SR, Run, data, read
from scores import by

# isort: split
sys.path.insert(0, str(HERE.parent / "0239-voice-and-gesture"))
from marked import save
from paired import paired_stats

OUT = DATA / "experiments" / HERE.name
FIELDS = [
    "middle",
    "joint",
    "support",
    "peak",
    "strong",
    "regular",
    "relative",
    "width",
    "pitch",
    "sd",
    "trend",
    "arch",
    "wobble",
    "persistence",
    "db",
]
__all__ = [
    "FIELDS",
    "HERE",
    "OUT",
    "Run",
    "by",
    "development",
    "paired_stats",
    "rank",
    "save",
    "test",
]


def development():
    g = data()
    p = OUT / "marked.pkl"
    if not p.exists():
        OUT.mkdir(exist_ok=True, parents=True)
        a = {}
        with Run("0254 Harmonics in marked calls", ["measure"]).stage(
            "measure"
        ) as stage:
            for i, r in enumerate(g, 1):
                x = read(r, SR)
                j = r["pos"] * HOP
                a[r["id"], r["sha"]] = fixed(x[j : j + LENGTH])
                if i % 20 == 0 or i == len(g):
                    stage.update(i, len(g))
        p.write_bytes(pickle.dumps(a, protocol=5))
    a = pickle.loads(p.read_bytes())
    assert len(a) == len(g)
    return [
        r | a[r["id"], r["sha"]] | {"beg": r["label"] == "beg", "db": r["level"]}
        for r in g
    ]


def rank(g, key):
    x, y = ([r[key] for r in g if r["beg"] == b] for b in (True, False))
    if not x or not y:
        return None
    return np.mean(0.5 + 0.5 * np.sign(np.subtract.outer(x, y)))


def test(g, fields=("bird", "date"), metrics=FIELDS, match=None, primary=None):
    z = []
    for v in by(g, *fields).values():
        x, y = ([r for r in v if r["beg"] == b] for b in (True, False))
        if not x or not y:
            continue
        if match is None:
            i, j = np.indices((len(x), len(y))).reshape(2, -1)
        else:
            ok = np.ones((len(x), len(y)), bool)
            for k, eps in match.items():
                ok &= (
                    abs(np.subtract.outer([r[k] for r in x], [r[k] for r in y]))
                    <= eps + 1e-8
                )
            i, j = np.where(ok)
            if not len(i):
                continue
        a = np.array([[r[k] for k in metrics] for r in x])
        b = np.array([[r[k] for k in metrics] for r in y])
        d = a[i] - b[j]
        z.append(
            {
                fields[0]: v[0][fields[0]],
                "rank": np.mean(0.5 + 0.5 * np.sign(d), axis=0),
                "diff": np.mean(d, axis=0),
                "positive": len(set(i)),
                "negative": len(set(j)),
                "pairs": len(i),
            }
        )
    h = by(z, fields[0])
    a = {
        "cells": len(z),
        "groups": len(h),
        **{k: sum(r[k] for r in z) for k in ("positive", "negative", "pairs")},
    }
    if not z:
        return a
    values = {
        k: np.stack([np.mean([w[k] for w in v], 0) for v in h.values()])
        for k in ("rank", "diff")
    }
    for i, k in enumerate(metrics):
        r, d = values["rank"][:, i], values["diff"][:, i]
        a[k] = {"rank": r.mean(), "win": sum(r > 0.5 + 1e-10), "delta": d.mean()}
        if k == primary:
            a[k].update(stats=paired_stats(r - 0.5, True), diff=paired_stats(d, False))
    return a
