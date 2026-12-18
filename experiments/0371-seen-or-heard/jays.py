import os
import sys
from pathlib import Path

os.environ.update(
    CUDA_VISIBLE_DEVICES="", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1"
)
HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0340-social-timing"),
    str(HERE.parents[1] / "crowgpt" / "src"),
]

import csv
import hashlib
import itertools
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np
from rooks import DATA

ROOT = DATA / "research" / "outside-stellers-jay-raptor-models"
TABLE = ROOT / "STJA_acoustic_responses_data_2-9-17_anon.csv"
DIGEST = "c3c5839e3aecea3203d8b483a95032c81bf52215cf153a766befad0501606d0a"
SPECIES = ("NOGO", "NOPO", "SSHA", "TOSO")
TASKS = ("raptor", "species")
PERIODS = ("Playback", "Post")


@dataclass
class Sample:
    house: np.ndarray
    keys: list
    x: np.ndarray

    def subset(self, keep):
        idx = np.flatnonzero(keep)
        return Sample(self.house[idx], [self.keys[i] for i in idx], self.x[idx])

    def counts(self):
        return {"sites": len(set(self.house)), "blocks": len(self.house)}


def block(r):
    return (
        int(r["House_code"]),
        r["State"],
        int(r["Replicate"]),
        r["Year"],
        int(r["Field_Season"]),
        r["Cue"],
    )


def read():
    if hashlib.sha256(TABLE.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Check acoustic summary")
    with TABLE.open() as src:
        rows = list(csv.DictReader(src))
    assert len(rows) == 358
    groups = defaultdict(dict)
    for row in rows:
        k = block(row)
        key = (row["Stimuli"], row["Playback"])
        if key in groups[k]:
            raise ValueError("Repeated treatment")
        groups[k][key] = row
    typed = {}
    for cue in ("A", "V"):
        x = []
        keys = []
        for k, values in sorted(groups.items()):
            if k[-1] != cue or not all(u in values for u in itertools.product(SPECIES, PERIODS)):
                continue
            trial = np.full((4, 2, 2, 4), np.nan)
            for i, s in enumerate(SPECIES):
                for j, p in enumerate(PERIODS):
                    fields = values[s, p]
                    for t, call in enumerate(("Wah", "Wek")):
                        for v, key in enumerate(("_Total", ".call", "_length", "_interval")):
                            q = fields[call + key]
                            if q not in ("NA", ""):
                                trial[i, j, t, v] = float(q)
            assert np.isfinite(trial[:, :, :, 0]).all()
            x.append(trial)
            keys.append(k)
        typed[cue] = Sample(np.array([v[0] for v in keys]), keys, np.stack(x))
    assert (len(typed["A"].house), len(typed["V"].house)) == (28, 9)
    assert len(groups) == 39
    return typed


def disjoint(data):
    a, v = data["A"], data["V"]
    train = a.subset(~np.isin(a.house, v.house))
    if set(train.house) & set(v.house):
        raise ValueError("Shared feeder site")
    return train, v


def house_weights(houses):
    unique, where = np.unique(houses, return_inverse=True)
    w = 1 / np.bincount(where)[where] / len(unique)
    assert np.isclose(w.sum(), 1)
    return w


def features(data, task, key):
    x = data.x[:, : (4 if task == "raptor" else 3)]
    totals = x[..., 0]
    full = totals.reshape(*totals.shape[:2], -1)
    if key == "total":
        return np.log1p(full)
    if key == "during":
        return np.log1p(totals[:, :, 0, :])
    if key == "after":
        return np.log1p(totals[:, :, 1, :])
    if key == "sum":
        return np.log1p(totals.sum(3))
    if key == "presence":
        return (full > 0).astype(float)
    other = x[..., 1:].reshape(*x.shape[:2], -1)
    if key == "structure":
        return np.concatenate([np.log1p(full), other], axis=-1)
    if key == "measured":
        return np.isfinite(other).astype(float)
    raise KeyError(key)


def target(task):
    if task == "raptor":
        return np.array([1.0, 1.0, 1.0, 0.0])[:, None]
    if task == "species":
        return np.eye(3)
    raise KeyError(task)


def fit(train, test, task, key="total", weight=None):
    x = features(train, task, key)
    q = features(test, task, key)
    w = house_weights(train.house) if weight is None else weight
    assert np.isclose(w.sum(), 1) and min(w) >= 0
    w = w[:, None, None] / x.shape[1]
    t = target(task)
    mask = np.isfinite(x)
    fill = np.nansum(x * w, axis=(0, 1)) / np.maximum(1e-12, (mask * w).sum((0, 1)))
    x = np.where(mask, x, fill)
    q = np.where(np.isfinite(q), q, fill)
    u = x - x.mean(axis=1, keepdims=True)
    scale = np.sqrt((w * u * u).sum((0, 1)))
    scale[scale < 1e-10] = 1.0
    z = u / scale
    cross = np.einsum("bna,bnd->ad", z * w, z)
    rhs = np.einsum("bna,nk->ak", z * w, t - t.mean(0))
    beta = np.linalg.solve(cross + 0.25 * np.eye(len(scale)), rhs)
    b = beta / scale[:, None]
    intercept = t.mean(0) - fill @ b
    return q @ b + intercept, b, intercept


def score(stat):
    return 0.5 + 0.5 * np.sign(np.where(np.abs(stat) < 1e-12, 0, stat))


def decisions(pred, task):
    if task == "raptor":
        return score(pred[:, :3, 0] - pred[:, 3:, 0])
    return np.stack(
        [
            score((pred[:, a, a] - pred[:, a, b]) + (pred[:, b, b] - pred[:, b, a]))
            for a, b in itertools.combinations(range(3), 2)
        ],
        axis=1,
    )


def aggregate(data, answers):
    return np.stack([answers[data.house == k].mean(0) for k in np.unique(data.house)])


def permutations(pred, task, houses):
    if task == "raptor":
        options = [[i for i in range(4) if i != j] + [j] for j in range(3, -1, -1)]
    else:
        options = list(itertools.permutations(range(3)))
    z = np.stack([decisions(pred[:, list(ix)], task).mean(1) for ix in options], axis=1)
    return np.stack([z[houses == s].mean(0) for s in np.unique(houses)])


def exact(matrix):
    # Every block contributes three half-credit decisions, with one or two blocks per site.
    scaled = np.rint(matrix * 12).astype(int)
    np.testing.assert_allclose(scaled / 12, matrix, atol=1e-10)
    ranks = Counter({0: 1})
    for x in scaled:
        nxt = Counter()
        for key, n in ranks.items():
            for v in x:
                nxt[key + int(v)] += n
        ranks = nxt
    observed = scaled[:, 0].sum()
    as_high = sum(n for k, n in ranks.items() if k >= observed)
    total = sum(ranks.values())
    assert total == scaled.shape[1] ** len(scaled)
    assert np.isclose(sum(k * n for k, n in ranks.items()) / total, 6 * len(scaled))
    return {"high": int(as_high), "out_of": int(total), "p": float(as_high / total)}


def first(pred):
    ties = np.abs(pred - pred.max(2, keepdims=True)) < 1e-12
    return np.diagonal(ties, axis1=1, axis2=2) / ties.sum(2)


def nonzero(test, pred, task):
    counts = test.x[..., 0].sum((2, 3)) > 0
    keep = np.stack(
        [
            counts[:, i] & counts[:, j]
            for i, j in (
                [(0, 3), (1, 3), (2, 3)]
                if task == "raptor"
                else list(itertools.combinations(range(3), 2))
            )
        ],
        1,
    )
    v = decisions(pred, task)
    per_house = []
    for h in np.unique(test.house):
        valid = keep & (test.house[:, None] == h)
        if valid.any():
            blocks = [v[k, ok].mean() for k, ok in enumerate(valid) if ok.any()]
            per_house.append(np.mean(blocks))
    return {
        "sites": len(per_house),
        "contrasts": int(keep.sum()),
        "score": float(np.mean(per_house)) if per_house else None,
    }


def summary(test, pred, task):
    scores = decisions(pred, task)
    by_house = aggregate(test, scores)
    matrix = permutations(pred, task, test.house)
    np.testing.assert_allclose(matrix[:, 0], by_house.mean(1))
    result = {
        "mean": float(by_house.mean()),
        "sites": by_house.mean(1).tolist(),
        "pairs": by_house.mean(0).tolist(),
        "raw": scores.sum(0).tolist(),
        "vocal": nonzero(test, pred, task),
    }
    if task == "species":
        f = first(pred)
        result.update(
            {
                "first_mean": float(aggregate(test, f).mean()),
                "first_total": float(f.sum()),
                "first_by_species": aggregate(test, f).mean(0).tolist(),
            }
        )
    return result
