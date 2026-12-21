"""Exploratory matched checks on the apparent change in the pace relationship."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0147-how-early-is-count-predictable"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "0138-caw-endings"))
from endings import aggregate, summary
from forecasting import data, weights


def match(rows):
    g = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["n"] >= 3:
            g[r["who"], r["rid"]][min(r["n"], 5)].append(
                np.diff(r["spans"][:, 0])[0] * 10
            )
    keys = [k for k, v in g.items() if len(v) == 3]
    if not keys:
        return None
    a, b, c = np.array([[np.mean(g[k][n]) for n in [3, 4, 5]] for k in keys]).T
    who = [k[0] for k in keys]
    return {
        "cells": len(who),
        "three_four": summary(aggregate(who, a - b)),
        "four_five": summary(aggregate(who, b - c)),
        "curvature": summary(aggregate(who, a - 2 * b + c)),
    }


def rates(rows, at):
    sub = [r for r in rows if r["n"] >= at]
    who = np.array([r["who"] for r in sub])
    y = np.array([r["n"] > at for r in sub])
    t = np.array([r["spans"][1, 0] - r["spans"][0, 0] for r in sub])
    w = weights(sub)
    # Keep all observations of each recordist together in the bootstrap.
    rng = np.random.default_rng(149)
    labels, idx = np.unique(who, return_inverse=True)
    bins = {}
    rates = []
    parts = []
    for start, stop in [(0, 40), (40, 50), (50, 60), (60, 70), (70, 10000)]:
        mask = (t >= start) & (t < stop)
        top = np.bincount(idx, weights=w * mask * y)
        den = np.bincount(idx, weights=w * mask)
        parts.append([top, den])
        bins[start] = {
            "n": int(mask.sum()),
            "people": int(sum(den > 0)),
            "mean": top.sum() / den.sum(),
        }
    m = np.array(parts)
    for _ in range(25):
        counts = rng.multinomial(
            len(labels), np.full(len(labels), 1 / len(labels)), size=200
        )
        ratios = counts @ m[:, 0].T / np.maximum(counts @ m[:, 1].T, 1e-10)
        rates.append(ratios)
    samples = np.vstack(rates)
    for k, v in enumerate(bins.values()):
        v["lo"], v["hi"] = np.percentile(samples[:, k], [2.5, 97.5])
    return bins


if __name__ == "__main__":
    d = data()
    result = {k: match(v) for k, v in d.items()}
    result["rates"] = {k: rates(d["test"], k) for k in [3, 4]}
    print(result["test"], result["train"], result["named"])
    print(result["rates"][3])
    (HERE / "check.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
