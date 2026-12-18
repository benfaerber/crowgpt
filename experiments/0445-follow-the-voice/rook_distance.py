"""Learn a comparison on two captive colonies, independent of any target data."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(HERE),
    str(HERE.parent / "0444-marked-american-crows"),
    str(HERE.parent / "0430-contact-across-recordings"),
]
import mark_score as ms  # isort: skip
import contact_score as cs  # isort: skip
import numpy as np

ma = ms.ma
Run = ma.Run
OUT = ma.wa.nm.DATA / "experiments" / HERE.name


import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations

from sklearn.linear_model import LogisticRegression

__all__ = [
    "HERE",
    "OUT",
    "Run",
    "cases",
    "coefficients",
    "cs",
    "load",
    "ma",
    "ms",
    "normalize",
    "prepare",
]
C_GRID = (0.001, 0.01, 0.1, 1.0, 10.0)
SAMPLES = 384
KEYS = ("ear", "spectrum")
METHODS = ("voice", "ear", "spectrum", "untrained", "plain_ear", "plain_spectrum")
CACHE = OUT / "rook.npz"


@dataclass
class Case:
    day: tuple
    group: object
    bird: object
    query: np.ndarray
    correct: np.ndarray
    rivals: dict


def cases(d, include=None, match=(), block=None):
    """One observation is a bird with a reference date and a later query date."""
    ids = d["name"]
    when = d["date"]
    if include is None:
        include = np.ones(len(ids), bool)
    assert len(np.unique(d["sha"][include])) == include.sum()
    groups = defaultdict(dict)
    criteria = {}
    home = {}
    for t in np.unique(when[include]):
        on_day = np.flatnonzero(include & (when == t))
        for b in np.unique(ids[on_day]):
            rows = on_day[ids[on_day] == b]
            groups[t][b] = rows
            for i in rows:
                k = tuple(d[key][i] for key in match)
                assert criteria.setdefault(b, k) == k
                g = d[block][i] if block else 0
                assert home.setdefault(b, g) == g
    out = []
    for a, b in combinations(sorted(groups), 2):
        for name, q in groups[b].items():
            if name not in groups[a]:
                continue
            rivals = {k: r for k, r in groups[a].items() if k != name and criteria[k] == criteria[name]}
            if rivals:
                out.append(Case((a, b), home[name], name, q, groups[a][name], rivals))
    return out


def draw(c, seed, n=SAMPLES):
    by_bird = defaultdict(list)
    for r in c:
        by_bird[r.bird].append(r)
    rng = np.random.default_rng(seed)
    choose = lambda a: a[rng.integers(len(a))]
    rows = []
    for group in by_bird.values():
        for _ in range(n):
            r = choose(group)
            rows.append((choose(r.query), choose(r.correct), choose(choose(list(r.rivals.values())))))
    return np.array(rows).T


def training():
    d = ma.wa.nm.voice.read()
    groups = ma.wa.nm.ro.load()[1]
    assert set(d["year"]) == {2020, 2022}
    sexes = {y: dict(zip(g.names, g.sex, strict=True)) for y, g in groups.items()}
    d["sex"] = np.array([sexes[y][v] for y, v in zip(d["year"], d["name"], strict=True)])
    cv = []
    for site, y in zip("AB", (2020, 2022), strict=True):
        ix = d["year"] == y
        c = cases(d, ix, match=("sex",))
        q, j, k = draw(c, 445 + y)
        assert np.all(d["name"][q] == d["name"][j]) and np.all(d["name"][q] != d["name"][k])
        assert np.all(d["date"][q] > d["date"][j]) and np.all(d["date"][j] == d["date"][k])
        assert np.all(d["sex"][q] == d["sex"][k])
        cv.append(
            (
                site,
                ix,
                np.stack([q, j, k]),
                {
                    "calls": int(ix.sum()),
                    "dates": len(np.unique(d["date"][ix])),
                    "cases": len(c),
                    "birds": len(np.unique(d["name"][q])),
                    "triples": len(q),
                    "distinct": len(set(zip(q, j, k, strict=True))),
                },
            )
        )
    assert not set(d["name"][cv[0][1]]) & set(d["name"][cv[1][1]])
    return d, cv


def scales(d, train):
    p = {}
    for name in KEYS:
        v = np.asarray(d[name][train], float)
        p["mean_" + name] = v.mean(0)
        p["scale_" + name] = np.maximum(1e-7, v.std(0))
    return p


def normalize(d, p, prefix=""):
    """Only means and scales from the reference population."""
    x = []
    for name in KEYS:
        v = (np.asarray(d[prefix + name], float) - p["mean_" + name]) / p["scale_" + name]
        x.append(np.clip(v, -5, 5) / np.sqrt(v.shape[1]))
    return np.column_stack(x)


def margin(x, indices):
    q, j, k = indices
    return abs(x[q] - x[k]) - abs(x[q] - x[j])


def fit(u, c):
    a = np.vstack([u, -u])
    y = np.repeat([1, 0], len(u))
    model = LogisticRegression(C=c, solver="lbfgs", max_iter=500, tol=1e-6, fit_intercept=False)
    model.fit(a, y)
    assert model.n_iter_[0] < model.max_iter
    return model.coef_[0].copy()


def coefficients(p):
    """Learned single blocks mask one half of the same model."""
    u = p["weights"]
    a = len(p["mean_ear"])
    b = len(p["mean_spectrum"])
    assert len(u) == a + b and u.ndim == 1 and np.isfinite(u).all()
    i = np.arange(a + b) < a
    ea = i / np.sqrt(a)
    sp = (~i) / np.sqrt(b)
    return np.column_stack([u, i * u, (~i) * u, ea + sp, ea, sp])


def seal(p):
    h = hashlib.sha256()
    for key, x in sorted(p.items()):
        h.update(key.encode())
        h.update(np.asarray(x, dtype="<f8").tobytes())
    return h.hexdigest()


def load():
    with np.load(CACHE, allow_pickle=False) as f:
        p = dict(f)
    report = json.loads((HERE / "fit.json").read_text())
    if seal(p) != report["sha256"]:
        raise ValueError("Comparison weights and fit summary disagree")
    return p


def choose_c(d, cv, stage):
    result = {"train": {}, "validation": {}, "C": C_GRID, "sample_per_bird": SAMPLES}
    for (site, ix, idx, info), (target, _, other, _) in zip(cv, cv[::-1], strict=True):
        result["train"][site] = info
        p = scales(d, ix)
        x = normalize(d, p)
        train = margin(x, idx)
        val = margin(x, other)
        metrics = []
        for i, c in enumerate(C_GRID):
            w = fit(train, c)
            metrics.append(float(ms.win(val @ w).mean()))
            stage.update(len(result["validation"]) * len(C_GRID) + i + 1, len(cv) * len(C_GRID))
        result["validation"][site + "_to_" + target] = metrics
    score = np.mean(list(result["validation"].values()), axis=0)
    result["chosen"] = C_GRID[score.argmax()]
    return result


def prepare():
    job = Run("0445 Captive comparison", ["design", "transfer", "freeze"])
    with job.stage("design"):
        d, cv = training()
    with job.stage("transfer") as st:
        result = choose_c(d, cv, st)
    with job.stage("freeze"):
        p = scales(d, np.ones(len(d["name"]), bool))
        x = normalize(d, p)
        idx = np.column_stack([r[2] for r in cv])
        u = margin(x, idx)
        p["weights"] = fit(u, result["chosen"])
        result["sha256"] = seal(p)
        result["negative"] = int((p["weights"] < 0).sum())
        result["width"] = len(p["weights"])
        OUT.mkdir(exist_ok=True, parents=True)
        np.savez_compressed(CACHE, **p)
        (HERE / "fit.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
        load()
        print(result)


if __name__ == "__main__":
    prepare()
