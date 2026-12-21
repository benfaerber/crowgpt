"""Same-file comparisons and a different model family on the original split."""

import json
import pickle
from collections import defaultdict

import numpy as np
from ending_forecast import trials
from measure import HERE, OUT
from models import aggregate, blocks, loss, summary, weights
from sklearn.ensemble import HistGradientBoostingClassifier


def matched(rows, tolerance=5):
    pools = defaultdict(list)
    for r in rows:
        pools[r["rid"], r["k"]].append(r)
    for (rid, k), cell in pools.items():
        for a in cell:
            if not a["target"]:
                continue
            for b in cell:
                if b["target"]:
                    continue
                u, v = [np.diff(z["spans"][:k, 0]) for z in (a, b)]
                if np.max(abs(u - v)) <= tolerance:
                    yield a, b


def match_score(pairs):
    cells = defaultdict(list)
    for a, b in pairs:
        diff = np.array([a[key] - b[key] for key in ("time", "envelope", "sound")])
        cells[a["who"], a["rid"], a["k"]].append(0.5 + 0.5 * np.sign(diff))
    people = [k[0] for k in cells]
    out = {"pairs": len(pairs), "cells": len(cells), "recordists": len(set(people))}
    avg = np.array([np.mean(v, axis=0) for v in cells.values()])
    rates = [aggregate(people, v) for v in avg.T]
    for key, r in zip(("time", "envelope", "sound"), rates):
        out[key] = summary(r, 0.5)
    out["lift"] = summary(rates[2] - rates[1])
    return out


def nonlinear(data, lead, window):
    rows, k, t, y = zip(*trials(data, lead))
    y = np.array(y)
    who = np.array([r["who"] for r in rows])
    train = np.array([r["group"] == "train" for r in rows])
    w = weights(who[train])
    feats = np.stack([r[window][i - 3 : i] for r, i in zip(rows, k)])
    d = blocks(np.array(t), feats)
    losses = {}
    for key in ("time", "envelope", "sound"):
        m = HistGradientBoostingClassifier(
            max_iter=80,
            max_leaf_nodes=7,
            learning_rate=0.05,
            l2_regularization=2,
            early_stopping=False,
            random_state=153,
        )
        m.fit(d[key][train], y[train], sample_weight=w / w.mean())
        p = m.predict_proba(d[key][~train])[:, 1]
        losses[key] = loss(y[~train], p)
    return {
        a + "_over_" + b: summary(aggregate(who[~train], losses[b] - losses[a]))
        for a, b in [("envelope", "time"), ("sound", "envelope"), ("sound", "time")]
    }


def main():
    from scan import Run

    data = [
        r
        for r in pickle.loads((OUT / "features.pkl").read_bytes())
        if r["group"] in ("train", "test")
    ]
    out = {}
    with Run("0153 tempo matching", ["check"]).stage("check") as stage:
        for window in ("early", "whole"):
            for lead in [0, 1]:
                name = f"{window}-{lead}"
                rows = pickle.loads((OUT / f"{name}.pkl").read_bytes())
                pairs = list(matched(rows))
                clean = [(a, b) for a, b in pairs if a["clean"] and b["clean"]]
                out[name] = {
                    "all": match_score(pairs),
                    "clean": match_score(clean),
                    "nonlinear": nonlinear(data, lead, window),
                }
                stage.update(len(out), 4)
                print(
                    name,
                    out[name]["all"]["sound"],
                    out[name]["all"]["lift"],
                    out[name]["nonlinear"]["sound_over_envelope"],
                )
    (HERE / "checks.json").write_text(json.dumps(out, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
