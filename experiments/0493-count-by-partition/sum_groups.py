import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0491-fifteen-voices"))
import partition as pt  # isort: skip
from math import exp, log, sqrt

import numpy as np
from numba import njit

pr = pt.pr
vs = pt.vs
Run = pt.Run


BETA = (4, 8, 16)
METHODS = ("full_plain", "length", "level")
STRATEGIES = ("evidence4", "evidence8", "evidence16", "best", "partition", "profile", "both")
SPLITS = ("independent", "scramble", "uneven", "recording")


@njit(cache=True, nogil=True)
def _sums(s, groups, edges, start, chosen, remaining):
    out = np.empty((len(s), 3))
    w = np.empty((len(groups), 3))
    ways = np.empty((len(start) - 1, 3))
    ways[0, :] = 1.0
    for t in range(len(s)):
        for i in range(len(groups)):
            total = 0.0
            for h in edges[i]:
                total += s[t, h]
            q = exp(4 * total)
            w[i, 0] = q
            w[i, 1] = q * q
            w[i, 2] = (q * q) * (q * q)
        for i in range(1, len(ways)):
            a = 0.0
            b = 0.0
            c = 0.0
            for j in range(start[i], start[i + 1]):
                h = chosen[j]
                r = remaining[j]
                a += w[h, 0] * ways[r, 0]
                b += w[h, 1] * ways[r, 1]
                c += w[h, 2] * ways[r, 2]
            ways[i, 0] = a
            ways[i, 1] = b
            ways[i, 2] = c
        out[t, :] = ways[-1, :]
    return (out,)


def evidence(s, space):
    """Columns are log averages for beta = 4, 8, 16, maximum and gap."""
    n = space.n
    n_pos = n * (space.size - 1) // 2
    norm = sqrt(n_pos * (1 - (space.size - 1) / (n - 1)))
    v = s / norm
    (total,) = pt.parts(_sums, v, space)
    z, vals = pt.best(v, space)
    logmean = np.log(total) - log(space.count)
    logmean[np.abs(logmean) < 1e-12] = 0
    assert np.isfinite(logmean).all()
    assert np.all(logmean >= -1e-10)
    assert np.all(logmean <= np.outer(vals[:, 0], BETA) + 1e-10)
    return z, np.column_stack([logmean, vals[:, 0], vals[:, 0] - vals[:, 1]])


def extract(d, truth):
    s = pt.normalize(d)
    features = []
    solved = []
    i, j = np.triu_indices(15, 1)
    for size in (5, 3):
        z, x = evidence(s, pt.graph(size))
        features.append(x)
        ok = ((z[:, i] == z[:, j]) == (truth[:, i] == truth[:, j])).all(1)
        solved.append(ok)
    u, v = features
    profile = pr.profile(d)
    return {
        "raw": (v - u)[:, :4],
        "partition": np.hstack(features),
        "profile": profile,
        "both": np.hstack([u, v, profile]),
        "solved": np.column_stack(solved),
    }


def collect(site, p, st):
    modes = SPLITS if site != "contact" else SPLITS[:3]
    out = {}
    work = {m: len(list(pr.nc.group_rows(vs.load(site), m))) for m in modes}
    total = sum(v * (3 if k == "independent" else 1) for k, v in work.items())
    done = 0
    for mode in modes:
        groups = []
        for g, m, sets, truth in pr.data(site, mode, p, seed=493000):
            for name in METHODS if mode == "independent" else METHODS[:1]:
                d = m[name][sets[:, :, None], sets[:, None, :]]
                for method, x in extract(d, truth[sets]).items():
                    g.X[name + "_" + method] = x
                done += 1
                st.update(done, total)
            groups.append(g)
        out[mode] = groups
    return out


def ranks(z, correct):
    w = vs.fl.ms.win(z)
    joint = correct[:, 0] * (1 - w) + correct[:, 1] * w
    x, y = np.split(joint, 2)
    return pr.score(z) + [float(x.mean()), float(y.mean())]


def scores(g, fits):
    out = {}
    for name in METHODS:
        if name + "_raw" not in g.X:
            continue
        corr = g.X[name + "_solved"]
        for i, method in enumerate(STRATEGIES):
            label = name + "_" + method
            z = g.X[name + "_raw"][:, i] if i < 4 else fits[label].predict(g.X[label])
            out[label] = ranks(z, corr)
    return {"index": g.index, "calls": g.n_calls, "birds": g.n_birds, "scores": out}


def compare(rows, target):
    training = [g for s in vs.SITES if s not in pr.TRANSFER[target] for g in rows[s]["independent"]]
    fits = {}
    for method in STRATEGIES[4:]:
        for name in METHODS:
            key = name + "_" + method
            fits[key] = pr.learn(training, key)
    out = {}
    for m in rows[pr.TRANSFER[target][0]]:
        sites = {}
        for site in pr.TRANSFER[target]:
            groups = [scores(g, fits) for g in rows[site][m]]
            sites[site] = {"groups": groups, "scores": pr.means([g["scores"] for g in groups])}
        out[m] = {"sites": sites, "scores": pr.means([g["scores"] for g in sites.values()])}
    v = out["independent"]["scores"]
    out["passes"] = {}
    for method in STRATEGIES:
        z = v["full_plain_" + method]
        out["passes"][method] = (
            z[0] >= 0.65
            and min(z[1:3]) >= 0.55
            and z[0] > max(v[k + "_" + method][0] for k in ("length", "level"))
        )
    return out
