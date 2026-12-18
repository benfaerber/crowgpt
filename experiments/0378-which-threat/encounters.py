"""Fixed rules and trial-level transfer for predator presentations."""

import csv
import hashlib
import io
import os
from pathlib import Path

os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DATA_DIR", HERE.parents[1] / "data")).expanduser()
SOURCE = DATA / "research" / "outside-magpie-social-alarm"

import numpy as np
from scipy.stats import rankdata
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

DIGEST = "406399ebbe3ec056b31f75506f8938a4b9542830beea8bae9ba1387400c7a8e6"
KIND = {"ground predator": "ground", "aerial predator": "hawk", "control species": "comparison"}


def read():
    (path,) = SOURCE.glob("*.csv")
    buf = path.read_bytes()
    if hashlib.sha256(buf).hexdigest() != DIGEST:
        raise ValueError("Unexpected presentation data")
    records = list(csv.DictReader(io.StringIO(buf.decode("cp1252"))))
    assert len(records) == len({v["Trial"] for v in records}) == 131

    def values(k, f=str):
        return np.array([f(r[k]) for r in records])

    count = values("nAllChat", int)
    clear = values("nclearChat", int)
    seconds = values("totClearchatdur", float)
    assert np.all((clear > 0) == (seconds > 0)) and np.all((count > 0) == values("binChat", int))
    assert np.all((clear >= 0) & (clear <= count))
    return {
        "year": values("Year"),
        "date": values("Date"),
        "party": values("simpleSocEnv2"),
        "treatment": values("Treatment"),
        "class": values("TreatCat", KIND.__getitem__),
        "count": count,
        "clear": clear,
        "duration": np.divide(seconds, clear, out=np.full(len(count), np.nan), where=clear > 0),
    }


def cells(d, a, b, include):
    for year in np.unique(d["year"]):
        for party in np.unique(d["party"]):
            take = (d["year"] == year) & (d["party"] == party) & include
            i = np.flatnonzero(take & (d["class"] == a))
            j = np.flatnonzero(take & (d["class"] == b))
            if len(i) and len(j):
                yield (year, party), i, j


def summarize(d, a, b, include, x, match=None):
    groups = {}
    trials = set()
    used = []
    for (year, party), i, j in cells(d, a, b, include):
        u, v = np.repeat(i, len(j)), np.tile(j, len(i))
        if match is not None:
            eligible = match(u, v)
            u, v = u[eligible], v[eligible]
        if not len(u):
            continue
        trials.update([*u, *v])
        score = 0.5 + 0.5 * np.sign(x[u] - x[v])
        assert np.all(np.isfinite(score))
        used.extend(score)
        groups.setdefault(year, {})[party] = {
            "first": len(set(u)),
            "second": len(set(v)),
            "contrasts": len(u),
            "mean": float(score.mean()),
        }
    if not used:
        return {"contrasts": 0}
    years = {str(k): float(np.mean([v["mean"] for v in year.values()])) for k, year in groups.items()}
    return {
        "contrasts": len(used),
        "wins": int(np.sum(np.array(used) == 1)),
        "ties": int(np.sum(np.array(used) == 0.5)),
        "trials": len(trials),
        "cells": groups,
        "years": years,
        "score": float(np.mean(list(years.values()))),
    }


def permutation(d, a, b, include, x, rng, n=19999):
    """The rank-sum identity counts ties halfway."""
    means = {}
    for (year, _), i, j in cells(d, a, b, include):
        ranks = rankdata(x[np.r_[i, j]])
        m, k = len(i), len(j)
        draw = rng.random((n, m + k)).argsort(1)[:, :m]
        score = (ranks[draw].sum(1) - m * (m + 1) / 2) / (m * k)
        means.setdefault(year, []).append(score)
    return np.mean([np.mean(values, axis=0) for values in means.values()], axis=0)


def calendar(d, rng, n=20000):
    dates = np.empty((n, len(d["date"])), int)
    for y in np.unique(d["year"]):
        use = d["year"] == y
        days, index = np.unique(d["date"][use], return_inverse=True)
        dates[:, use] = rng.multinomial(len(days), np.full(len(days), 1 / len(days)), size=n)[:, index]
    return dates


def divide(x, n):
    return np.divide(x, n, out=np.full(x.shape, np.nan), where=n > 0)


def sampled(d, a, b, include, x, w):
    """Compare the cross-product of trial counts after each date bootstrap."""
    by_year = {}
    complete = np.ones(len(w), bool)
    for (year, _), i, j in cells(d, a, b, include):
        outcomes = 0.5 + 0.5 * np.sign(x[i, None] - x[j][None, :])
        n = w[:, i].sum(1) * w[:, j].sum(1)
        rate = divide(((w[:, i] @ outcomes) * w[:, j]).sum(1), n)
        by_year.setdefault(year, []).append(rate)
        complete &= n > 0
    scores = np.array([divide(np.nansum(m, axis=0), np.isfinite(m).sum(0)) for m in by_year.values()])
    return scores.mean(0), complete


def interval(scores, complete):
    valid = np.isfinite(scores)
    return {
        "valid": int(valid.sum()),
        "ci": np.quantile(scores[valid], [0.025, 0.975]).tolist(),
        "all_cells": int(complete.sum()),
        "full_ci": np.quantile(scores[complete], [0.025, 0.975]).tolist() if complete.any() else None,
    }


def transfer(d, include, features):
    features = np.column_stack(features)
    score = np.full(len(include), np.nan)
    eligible = include & (d["class"] != "comparison")
    for year in np.unique(d["year"]):
        test = eligible & (d["year"] == year)
        train = eligible & (d["year"] != year)
        norm = StandardScaler().fit(features[train])
        model = LogisticRegression(C=1, class_weight="balanced")
        model.fit(norm.transform(features[train]), d["class"][train] == "ground")
        score[test] = model.decision_function(norm.transform(features[test]))
    return score
