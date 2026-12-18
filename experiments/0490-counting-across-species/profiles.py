import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0458-three-or-five"))
import neighbor_count as nc  # isort: skip

from dataclasses import dataclass

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

vs = nc.vs
Run = vs.Run

METHODS = ("full_plain", "first_plain", "full", "first", "length", "level")
MODES = ("independent", "scramble", "uneven", "recording", "background")
METRICS = ["balanced", "recall_3", "recall_5", "auc"]
TRANSFER = {"jackdaws": ("contact",), "rooks": ("A", "B")}
N = 1000


@dataclass
class Group:
    site: str
    index: int
    n_calls: int
    n_birds: int
    X: dict


def profile(d):
    """A set of 15 unlabeled calls gives 12 means and 12 SDs."""
    if d.shape[1:] != (15, 15) or not np.all(np.isinf(np.diagonal(d, axis1=1, axis2=2))):
        raise ValueError("Need 15 calls and excluded self-distances")
    r = np.sort(d, axis=2)[:, :, :14]
    if not np.isfinite(r).all():
        raise ValueError("Missing distance")
    delta = r[:, :, 1:-1] - r[:, :, :1]
    size = r[:, :, -1:] - r[:, :, :1]
    z = np.divide(delta, size, out=np.zeros_like(delta, dtype=float), where=size > 1e-12)
    return np.hstack([z.mean(1), z.std(1)])


def labels(n):
    assert n % 2 == 0
    return np.repeat([0, 1], n // 2)


def weights(groups, method):
    sites = [g.site for g in groups]
    return np.concatenate(
        [
            np.full(len(g.X[method]), 1 / (len(g.X[method]) * sites.count(g.site) * len(set(sites))))
            for g in groups
        ]
    )


@dataclass
class Fit:
    center: np.ndarray
    sd: np.ndarray
    coef: np.ndarray
    intercept: float

    def predict(self, x):
        return (x - self.center) / self.sd @ self.coef + self.intercept


def learn(groups, method):
    rows = [g.X[method] for g in groups]
    x = np.concatenate(rows)
    y = np.concatenate([labels(len(u)) for u in rows])
    w = weights(groups, method)
    center = w @ x
    sd = np.sqrt(w @ (x - center) ** 2)
    sd[sd < 1e-9] = 1.0
    mod = LogisticRegression(C=0.01, tol=1e-10, max_iter=1000).fit(
        (x - center) / sd, y, sample_weight=w * 2000
    )
    return Fit(center, sd, mod.coef_[0], float(mod.intercept_[0]))


def data(site, mode, p, seed=490000, n=N):
    d = vs.load(site)
    assert not set(d["sha"]) & set(vs.fx.wa.nm.voice.read()["sha"])
    for i, rows in nc.group_rows(d, mode):
        rng = np.random.default_rng(seed + 1000 * vs.SITES.index(site) + 100 * MODES.index(mode) + i)
        names, m = vs.scores(d, p, rows, mode)
        y = d["name"][rows]
        sets, truth = nc.pairs(y, rng, mode, n=n)
        yield (
            Group(site, i + 1, len(y), len(np.unique(y)), {}),
            dict(zip(names, np.moveaxis(m, 2, 0), strict=True)),
            sets.reshape(-1, 15),
            truth,
        )


def extract(m, sets):
    out = {}
    for name in METHODS + ("pre",):
        if name not in m:
            continue
        v = m[name][sets[:, :, None], sets[:, None, :]]
        if name == "full_plain":
            out["jump"] = nc.jumps(v)
        out[name] = profile(v)
    return out


def prepare(site, p, st):
    modes = MODES if site != "contact" else MODES[:3]
    out = {}
    for j, mode in enumerate(modes):
        groups = []
        for g, m, sets, _ in data(site, mode, p):
            g.X = extract(m, sets)
            groups.append(g)
        out[mode] = groups
        st.update(j + 1, len(modes))
    return out


def score(z):
    a, b = np.split(np.asarray(z), 2)
    x = float(vs.fl.ms.win(-a).mean())
    y = float(vs.fl.ms.win(b).mean())
    return [0.5 * (x + y), x, y, float(roc_auc_score(labels(len(z)), z))]


def means(scores):
    return {k: np.mean([v[k] for v in scores], axis=0).tolist() for k in scores[0]}


def group_result(g, fits):
    metrics = {
        k: score(x if k == "jump" else fits["first" if k == "pre" else k].predict(x))
        for k, x in g.X.items()
    }
    return {"index": g.index, "calls": g.n_calls, "birds": g.n_birds, "scores": metrics}


def evaluate(rows, target, names=METHODS):
    train = [g for s in vs.SITES if s not in TRANSFER[target] for g in rows[s]["independent"]]
    fits = {k: learn(train, k) for k in names}
    out = {}
    for mode in rows[TRANSFER[target][0]]:
        sites = {}
        for s in TRANSFER[target]:
            groups = [group_result(g, fits) for g in rows[s][mode]]
            sites[s] = {"groups": groups, "scores": means([g["scores"] for g in groups])}
        overall = means([s["scores"] for s in sites.values()])
        out[mode] = {"scores": overall, "sites": sites}
    return out


def save(result):
    (HERE / "results.json").write_text(json.dumps(result, indent=1, allow_nan=False) + "\n")
