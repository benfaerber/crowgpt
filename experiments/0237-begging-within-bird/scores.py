"""Evaluate files from the same juvenile without training on its territory or dates."""

from patches import B, data

# isort: split
import numpy as np
from marked import by
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

NAMES = ["archive", "new", "soft_archive", "soft_new", "level", "duration", "contrast"]


def fit(g, key="loud"):
    y = np.array([r["beg"] for r in g])
    assert len(set(y)) == 2
    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(class_weight="balanced", C=0.01, max_iter=2000),
    )
    return model.fit(np.stack([r[key] for r in g]), y)


def base():
    return [r | {"beg": r["label"] == "beg"} for r in data()]


def all_models():
    d = [r for r in base() if r["age"] == "juvenile"]
    return B.head().models["begging"], fit(d), fit(d, "quiet")


def label(g, archive, loud, quiet):
    # The quiet negative control is fit entirely on quieter excerpts.
    # Also use the high-energy model on the same excerpts as a diagnostic.
    for key, model, src in [
        ("archive", archive, "loud"),
        ("new", loud, "loud"),
        ("soft_archive", archive, "quiet"),
        ("soft_new", quiet, "quiet"),
        ("new_on_quiet", loud, "quiet"),
    ]:
        for r, v in zip(
            g, model.decision_function(np.stack([r[src] for r in g])), strict=True
        ):
            r[key] = float(v)
    return g


def holdout():
    g = base()
    archive = B.head().models["begging"]
    out = []
    for territory, test in by(g, "territory").items():
        dates = set(by(test, "date"))
        train = [
            r
            for r in g
            if r["age"] == "juvenile"
            and r["territory"] != territory
            and r["date"] not in dates
        ]
        if len(by(train, "beg")) != 2:
            continue
        assert not (set(by(train, "bird")) & set(by(test, "bird")))
        assert not (set(by(train, "date")) & dates)
        out.extend(label(test, archive, fit(train), fit(train, "quiet")))
    return out


def rank(x, y):
    return np.mean(0.5 + 0.5 * np.sign(np.subtract.outer(x, y)))


def match(g, fields):
    """Average all pos/neg rankings inside a cell, then average nested cells."""
    cells = []
    for h in by(g, *fields).values():
        if len(by(h, "beg")) < 2:
            continue
        x, y = ([r for r in h if r["beg"] == b] for b in (True, False))
        d = {k: h[0][k] for k in fields}
        for name in NAMES + ["new_on_quiet"]:
            d[name] = rank([r[name] for r in x], [r[name] for r in y])
        cells.append(d | {"pos": len(x), "neg": len(y)})
    res = {
        "cells": len(cells),
        "pos": sum(c["pos"] for c in cells),
        "neg": sum(c["neg"] for c in cells),
        "groups": {k: len(by(cells, k)) for k in fields},
    }
    if not cells:
        return res
    for name in NAMES + ["new_on_quiet"]:

        def average(v, keys, name=name):
            if not keys:
                return np.mean([z[name] for z in v])
            return np.mean([average(sub, keys[1:]) for sub in by(v, keys[0]).values()])

        vals = [average(v, fields[1:]) for v in by(cells, fields[0]).values()]
        res[name] = {
            "score": np.mean(vals),
            "units": vals,
            "wins": sum(x > 0.5 for x in vals),
        }
    return res
