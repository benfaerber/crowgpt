import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import io
import json

import numpy as np
from scipy.io import loadmat
from scipy.linalg import eigh
from scipy.spatial.distance import cdist
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

BASE = "data/acoustic/vocTypeSpectro"


def acoustic():
    with ll.archive() as z:
        tables, raw = [
            loadmat(io.BytesIO(z.read(ll.member(z, BASE + k + ".mat"))), simplify_cells=True)
            for k in ("Bird", "Data")
        ]
    src = tables["PCC_info_perbird"]
    names = np.char.upper(tables["name_grp"].astype(str))
    tags = np.char.upper(raw["vocTypeCuts"].astype(str))
    assert len(set(names)) == len(ll.CLASSES) and set(names) == set(ll.CLASSES)
    y = np.array([list(names).index(t) for t in tags])
    size = src["nvalid"].astype(int)
    assert len(size) == len(tables["birdNames"]) == 45 and int(src["nb"]) == 40
    # Segmentation is inferred, so require exact held-out count and classifier checks below.
    speaker = np.repeat(np.arange(len(size)), size)
    forest = src["Conf_RFP"].astype(int)
    stored = src["Conf_DFA"].astype(int)
    X = raw["Score50"][:, :40]
    assert np.isfinite(X).all() and len(y) == len(X) == len(speaker) == 7943
    assert np.array_equal(
        np.bincount(11 * speaker + y, minlength=11 * len(size)).reshape(-1, 11), forest.sum(2)
    )
    assert np.array_equal(stored.sum(axis=(1, 2)), size)
    assert order(y).tolist() == list(range(11))
    return names, speaker, y, X, stored, forest


def order(y):
    return np.array(list(dict.fromkeys(y)), int)


def align(stored, train):
    local = order(train)
    assert set(local) == set(range(len(stored)))
    idx = np.argsort(local)
    return stored[np.ix_(idx, idx)]


def classify(X, y, hold):
    """All nonzero canonical directions. No prior favoring a common category."""
    k = y.max() + 1
    x = X[~hold]
    labels = y[~hold]
    mean = np.stack([x[labels == j].mean(0) for j in range(k)])
    r = x - mean[labels]
    c = x - x.mean(0)
    roots, vec = eigh(c.T @ c, r.T @ r)
    basis = vec[:, 1 - k :]
    dist = cdist(X[hold] @ basis, mean @ basis)
    pred = dist.argmin(1)
    model = LinearDiscriminantAnalysis(priors=np.full(k, 1.0 / k)).fit(x, labels)
    independent = model.predict(X[hold])
    assert np.array_equal(independent, pred)
    matrix = np.bincount(k * y[hold] + pred, minlength=k * k).reshape(k, k)
    return matrix, float(roots[1 - k] - 1)


def matrices():
    names, b, y, x, raw, forest = acoustic()
    fitted = []
    aligned = []
    roots = []
    changed = []
    for i, m in enumerate(raw):
        h = b == i
        local = order(y[~h])
        a = align(m, y[~h])
        t, r = classify(x, y, h)
        if not np.array_equal(local, np.arange(len(names))):
            changed.append(
                {
                    "held_out": i + 1,
                    "order": names[local].tolist(),
                    "n": int(h.sum()),
                    "moved_true_labels": int((local[y[h]] != y[h]).sum()),
                    "old_rows": m.sum(1).tolist(),
                    "new_rows": a.sum(1).tolist(),
                }
            )
        fitted.append(t)
        aligned.append(a)
        roots.append(r)
    fitted, aligned = np.stack(fitted), np.stack(aligned)
    assert np.array_equal(aligned.sum(2), forest.sum(2))
    assert np.array_equal(aligned, fitted)
    info = {
        "folds": len(fitted),
        "cases": len(y),
        "categories": names.tolist(),
        "changed_folds": changed,
        "cells": int(fitted.size),
        "unmapped_errors": int((raw != fitted).sum()),
        "unmapped_abs": int(abs(raw - fitted).sum()),
        "corrected_errors": int((aligned != fitted).sum()),
        "smallest_root": float(min(roots)),
    }
    return names, raw, aligned, info


def metrics(m, names):
    t = m.sum(0)
    hit = t.diagonal()
    n = t.sum(1)
    family = np.array([ll.FAMILY[ll.CLASSES.index(k)] for k in names])
    within = family[:, None] == family[None, :]
    np.fill_diagonal(within, False)
    return {
        "n": int(n.sum()),
        "correct": int(hit.sum()),
        "within_errors": int(t[within].sum()),
        "recall": float((hit / n).mean()),
        "accuracy": float(hit.sum() / n.sum()),
        "types": {str(k): [int(a), int(b), float(a / b)] for k, a, b in zip(names, hit, n, strict=True)},
        "pairs": {
            f"{names[i]}_{names[j]}": [int(t[i, j]), int(t[j, i])]
            for i, j in zip(*np.nonzero(np.triu(within, 1)), strict=True)
        },
    }


def main():
    names, raw, aligned, out = matrices()
    for k, m in [("as_stored", raw), ("realigned", aligned)]:
        out[k] = metrics(m, names)
    (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
