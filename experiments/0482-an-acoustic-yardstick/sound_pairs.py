import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0481-subtracting-the-calendar"))
import dehistory as dh  # isort: skip

from itertools import combinations

import numpy as np
from scipy.io import loadmat
from scipy.spatial.distance import cdist, pdist
from scipy.stats import spearmanr

mc = dh.le.mc
ll = dh.le.ll
C = ll.CLASSES
MODELS = ("linear", "nearest", "half", "median", "double")


def binary(x, y, voice):
    """Nearest of two means after whitening by pooled within-type scatter."""
    out = np.empty(len(y))
    for s in np.unique(voice):
        test = voice == s
        left = x[~test & (y == 0)]
        right = x[~test & (y == 1)]
        a, b = left.mean(0), right.mean(0)
        u = left - a
        v = right - b
        w = np.linalg.solve(u.T @ u + v.T @ v, b - a)
        out[test] = (x[test] - (a + b) / 2) @ w
    return out


def pools(x, y, voice, width):
    out = []
    for k in np.unique(y):
        ix = np.flatnonzero(y == k)
        mask = voice[:, None] != voice[ix]
        assert mask.any(1).all()
        d = cdist(x, x[ix], "sqeuclidean")
        d[~mask] = np.inf
        value = [-d.min(1)]
        for factor in (0.5, 1.0, 2.0):
            value.append(np.exp(-d / (2 * (factor * width) ** 2)).sum(1) / mask.sum(1))
        out.append(np.stack(value))
    return np.stack(out, axis=-1)


def summarize(y, scores, speaker):
    hit = 0.5 + 0.5 * np.sign(scores) * (2 * y - 1)
    recalls = []
    caller = []
    for target in (0, 1):
        m = y == target
        recalls.append(hit[:, m].mean(1))
        by = [hit[:, m & (speaker == j)].mean(1) for j in np.unique(speaker[m])]
        caller.append(np.mean(by, 0))
    return np.mean(recalls, 0), np.mean(caller, 0)


def classify(x, y, voice, stage=None):
    rng = np.random.default_rng(482)
    width = float(np.median(pdist(x[rng.choice(len(x), size=min(1000, len(x)), replace=False)])))
    types = np.unique(y)
    A = np.zeros((2, len(MODELS), len(types), len(types)))
    pool = pools(x, y, voice, width)
    for k, (i, j) in enumerate(combinations(types, 2)):
        q = (y == i) | (y == j)
        flag = (y[q] == j).astype(int)
        s = voice[q]
        z = binary(x[q], flag, s)
        p = np.vstack([z, pool[:, q, j] - pool[:, q, i]])
        A[:, :, i, j] = A[:, :, j, i] = np.stack(summarize(flag, p, s))
        if stage is not None:
            stage.update(k + 1, 55)
    out = {
        name + suffix: table
        for maps, suffix in zip(A, ("", "_per_caller"), strict=True)
        for name, table in zip(MODELS, maps, strict=True)
    }
    means = np.stack([x[y == k].mean(0) for k in types])
    out["centroid"] = cdist(means, means)
    return out, width


def read():
    names, speaker, y, x, _, forest = mc.lo.acoustic()
    label = np.array([C.index(k) for k in names])[y]
    xi = [list(names).index(k) for k in C]
    out = {"forest_spectra": mc.sound(forest.sum(0))[0][np.ix_(xi, xi)]}
    with ll.archive() as z:
        m = loadmat(
            io.BytesIO(z.read(ll.member(z, "data/acoustic/vocTypePAFBird.mat"))), simplify_cells=True
        )
    key = m["PCC_Acoust_perbird"]
    idx = [list(np.char.upper(m["name_grp"].astype(str))).index(k) for k in C]
    v = key["Conf_DFA"]
    w = key["Conf_RFP"]
    assert v.sum() == w.sum() == 8136 and np.array_equal(v.sum(2), w.sum(2))
    for k, t in zip(("linear_features", "forest_features"), (v, w), strict=True):
        out[k] = mc.sound(t.sum(0))[0][np.ix_(idx, idx)]
    return x, label, speaker, out


def report(d, ref):
    u = dh.family(d)
    i, j = np.triu_indices(len(d), 1)
    fam = np.array(ll.FAMILY)
    u["correlations"] = {k: float(spearmanr(v[i, j], d[i, j]).statistic) for k, v in ref.items()}
    u["within_pair"] = {
        C[a] + "_" + C[b]: float(d[a, b]) for a, b in zip(i, j, strict=True) if fam[a] == fam[b]
    }
    return u


def maps():
    c = dh.le.cases(*dh.le.inputs())
    delta, _ = dh.crossfit(c)
    ref = {k: dh.matrix(c, w, c.bird >= 0) for k, w in dh.variants(c, delta) if k in {"raw", "adjusted"}}
    ref["eleven"] = c.sound
    return ref


def main():
    phases = ["Reference", "Across callers", "Compare"]
    run = ll.Run("0482 Sound alone and call families", phases)
    with run.stage(phases[0]):
        x, y, voice, other = read()
        ref = maps()
    with run.stage(phases[1]) as stage:
        d, width = classify(x, y, voice, stage)
    with run.stage(phases[2]):
        all_maps = {**d, **other, **ref}
        out = {"width": width, "models": {k: report(t, ref) for k, t in all_maps.items()}}
        out["linear_matrix"] = d["linear"].tolist()
        (HERE / "results.json").write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    return out
