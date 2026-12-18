import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "0469-decisions-on-the-last-day"))
import listening_log as ll  # isort: skip

import json

import numpy as np

sys.path.insert(0, str(HERE.parent / "0473-the-first-held-out-bird"))
import label_order as lo  # isort: skip

from numba import njit
from scipy.spatial import procrustes
from scipy.spatial.distance import cdist
from scipy.special import logit

TYPES = np.array(ll.CLASSES)
GROUPS = np.array([0, 1, 1, 1, 2, 2, 3, 3, 4, 4, 5])
ASSIGN = np.array([1, 1, 1, 2, 2, 3, 3, 4, 4, 0, 5])
CURRENT = np.arange(11)
SCHEMES = {
    "saved": ("none", "ac"),
    "none": ("none", "none"),
    "own": ("be", "ac"),
    "acoustic": ("ac", "ac"),
    "behavior": ("be", "be"),
    "reverse": ("be", "none"),
}


def studies():
    a = ll.cached()
    with ll.archive() as z:
        order = list(dict.fromkeys(b for b, d in ll.schedule(z)))
    idx = [sorted(order).index(b) for b in order]
    keep = a["last"] & a["keep"]
    ids = ((a["bird"] * 11 + a["goal"]) * 11 + a["call"]) * 2 + a["peck"]
    m = np.bincount(ids[keep], minlength=12 * 11 * 11 * 2).reshape(12, 11, 11, 2)[idx]
    assert m.sum() == 73329
    names, raw, aligned, _ = lo.matrices()
    ix = np.array([list(names).index(k) for k in TYPES])
    return m, raw, aligned, ix


def distance(ell, ref):
    # Each entry of ell is log odds of "yes" in natural log units.
    # ref is the log odds for the aggregate alternative.
    d = ell.diagonal()[:, None] - ell
    orig = (d + d.T) / (2 * np.log(2))
    shift = float(np.max(ell.diagonal() - ref) / np.log(2))
    return orig, shift


def choices(m):
    """Input axes target, stimulus, decision (wait = 0)."""
    n = m.sum(2)
    if n.min() < 1:
        raise ValueError("empty behavioral comparison")
    wait = m[:, :, 0]

    def odds(w, n):
        return logit(np.clip(w, 0.5, n - 0.5) / n)

    return distance(odds(wait, n), odds(wait.sum(1) - wait.diagonal(), n.sum(1) - n.diagonal()))


def sound(m):
    x = np.where(m > 0, m, 0.5)
    p = x / x.sum(1, keepdims=True)
    return distance(logit(p), logit((1 - p.diagonal()) / (len(x) - 1)))


def shift(d, value):
    x = d + value
    np.fill_diagonal(x, 0)
    return x


@njit(cache=True)
def solve(d, starts, legacy, tol, max_iter):
    """Metric stress majorization. Save pre-step stress for the historical stopping rule."""
    n = len(d)
    best = 1.0e300
    dims = starts.shape[2]
    result = np.zeros((n, dims))
    max_steps = 0
    for h in range(len(starts)):
        x = starts[h].copy()
        prev = -1.0
        for t in range(max_iter):
            loss = 0.0
            tmp = np.zeros_like(x)
            norm = 0.0
            for i in range(n):
                for j in range(i):
                    s = 0.0
                    for k in range(dims):
                        s += (x[i, k] - x[j, k]) ** 2
                    a = np.sqrt(s)
                    norm += s
                    loss += (a - d[i, j]) ** 2
                    r = d[i, j] / (a if a else 1.0e-5)
                    for k in range(dims):
                        delta = r * (x[i, k] - x[j, k]) / n
                        tmp[i, k] += delta
                        tmp[j, k] -= delta
            if legacy:
                x = tmp
                scale = 0.0
                for i in range(n):
                    s = 0.0
                    for k in range(dims):
                        s += x[i, k] ** 2
                    scale += np.sqrt(s)
                if prev >= 0 and prev - loss / max(scale, 1.0e-15) < tol:
                    break
                prev = loss / max(scale, 1.0e-15)
            else:
                if prev >= 0 and prev - loss < tol * max(norm, 1.0e-15):
                    break
                prev = loss
                if t < max_iter - 1:
                    x = tmp
        if loss < best:
            best = loss
            result = x.copy()
            max_steps = t + 1
    return result, best, max_steps


def starts(n=10, dim=2, seed=0):
    return np.random.RandomState(seed).uniform(size=(n, 11, dim))


def project(d, init=None, legacy=True):
    if init is None:
        init = starts()
    return solve(d, init, legacy, 0.001 if legacy else 1.0e-9, 300 if legacy else 2500)


def qscore(x, groups=GROUPS):
    within = []
    across = []
    for g in np.unique(groups):
        yes = groups == g
        sq = np.square(x - x[yes].mean(axis=0)).sum(1)
        within.append(sq[yes].mean())
        across.append(sq[~yes].mean())
    return float(np.mean(across) / np.mean(within))


def direct(d):
    i, j = np.triu_indices(len(d), 1)
    inside = GROUPS[i] == GROUPS[j]
    x = d[i, j][inside]
    y = d[i, j][~inside]
    return {
        "min": float(d[i, j].min()),
        "negative": int((d[i, j] < 0).sum()),
        "within": float(x.mean()),
        "between": float(y.mean()),
        "gap": float(y.mean() - x.mean()),
        "rank": float(np.mean(np.sign(np.round(y[:, None] - x, 12)) * 0.5 + 0.5)),
    }


def single(m, s, ix):
    b, db = choices(m)
    a, da = sound(s)
    off = {"none": 0.0, "be": db, "ac": da}
    result = {"offsets": off, "direct": {"behavior": direct(b), "sound": direct(a[np.ix_(ix, ix)])}}
    for name, (j, k) in SCHEMES.items():
        p = project(shift(b, off[j]))[0]
        r = project(shift(a, off[k]))[0][ix]
        result[name] = {
            "choice": qscore(p),
            "sound": qscore(r),
            "ratio": qscore(p) / qscore(r),
            "disparity": float(procrustes(p, r)[2]),
        }
    return result


@njit(cache=True)
def shuffled(x, orders):
    """Three then three pairs then two singletons. Q uses squared distances."""
    out = np.empty(len(orders))
    bounds = (0, 3, 5, 7, 9, 10, 11)
    for k in range(len(orders)):
        within = 0.0
        across = 0.0
        for g in range(6):
            lo, hi = bounds[g], bounds[g + 1]
            for h in range(x.shape[1]):
                m = 0.0
                for j in range(lo, hi):
                    m += x[orders[k, j], h] / (hi - lo)
                for j in range(11):
                    d = (x[orders[k, j], h] - m) ** 2
                    if lo <= j < hi:
                        within += d / (hi - lo)
                    else:
                        across += d / (11 - hi + lo)
        out[k] = across / within
    return out


def draws(n=1000, nperm=1000):
    rng = np.random.RandomState(123)
    for _ in range(n):
        b = rng.choice(12, size=12)
        a = rng.choice(45, size=45)
        perms = np.stack([rng.permutation(11) for _ in range(nperm)])
        yield b, a, perms


def summarize(x):
    return {
        "mean": float(np.mean(x)),
        "twice_sd": float(2 * np.std(x)),
        "quantiles": np.quantile(x, [0.025, 0.5, 0.975]).tolist(),
    }


def paired(x, y):
    return {
        "choice": summarize(x),
        "sound": summarize(y),
        "difference": summarize(x - y),
        "ratio_of_means": float(x.mean() / y.mean()),
        "larger": int((x > y).sum()),
        "n": len(x),
    }


def bootstrap(m, raw, fixed, ix, stage=None, n=1000, nperm=1000):
    init = starts()
    vals = np.zeros((n, 2, len(SCHEMES), 2))
    safe = np.zeros((n, 2, 2))
    null = np.zeros((n, 3))
    other = np.zeros((n, 4))
    direct_stats = np.zeros((n, 3, 2))
    negative = np.zeros((n, 3), int)
    for t, (i, j, perms) in enumerate(draws(n, nperm)):
        b, db = choices(m[i].sum(0))
        bm = {}
        for name, s in [("none", 0.0), ("be", db)]:
            bm[name] = project(shift(b, s), init)[0]
        z = direct(b)
        direct_stats[t, 0] = z["rank"], z["gap"]
        negative[t, 0] = z["negative"]
        null[t, 0] = (shuffled(bm["none"], perms) > qscore(bm["none"]) + 1.0e-10).mean()
        for version, inp in enumerate([raw, fixed]):
            ac = inp[j].sum(0)
            a, da = sound(ac)
            z = direct(a[np.ix_(ix, ix)])
            direct_stats[t, 1 + version] = z["rank"], z["gap"]
            negative[t, version + 1] = z["negative"]
            bm["ac"] = project(shift(b, da), init)[0]
            am = {
                name: project(shift(a, s), init)[0][ix]
                for name, s in [("none", 0.0), ("ac", da), ("be", db)]
            }
            bv = {k: qscore(x) for k, x in bm.items()}
            av = {k: qscore(x) for k, x in am.items()}
            for k, (bs, acoustic) in enumerate(SCHEMES.values()):
                vals[t, version, k] = bv[bs], av[acoustic]
            null[t, version + 1] = (shuffled(am["ac"], perms) > av["ac"] + 1.0e-10).mean()
            if version == 1:
                # Additional checks after seeing negative bootstrap dissimilarities.
                for col, (d, idx) in enumerate(((b, CURRENT), (a, ix))):
                    safe[t, 0, col] = qscore(project(np.maximum(d, 0), init)[0][idx])
                    safe[t, 1, col] = qscore(project(shift(d, -d.min()), init)[0][idx])
            if version == 0:
                left, right, dis = procrustes(bm["none"], am["ac"])
                ds = np.square(left - right[perms]).sum((1, 2))
                other[t] = (
                    np.mean(ac.diagonal() / ac.sum(1)),
                    dis / 11,
                    ds.mean() / 11,
                    np.mean(ds < dis - 1.0e-10),
                )
        if stage is not None and (t % 100 == 99 or t == 0):
            stage.update(t + 1, n)
    result = {
        "draws": n,
        "permutations_per_draw": nperm,
        "negative_samples": (negative > 0).sum(0).tolist(),
        "max_negative": negative.max(0).tolist(),
        "aligned_nonnegative": {"clip": paired(*safe[:, 0].T), "minimum_offset": paired(*safe[:, 1].T)},
        "random_group_tail": null.mean(0).tolist(),
        "as_saved": {
            "macro_recall": summarize(other[:, 0]),
            "disparity_per_type": summarize(other[:, 1]),
            "permuted_disparity_mean": float(other[:, 2].mean()),
            "saved_alignment_tail": float(other[:, 3].mean()),
        },
    }
    for i, name in enumerate(["original", "aligned"]):
        result[name] = {label: paired(*vals[:, i, k, :].T) for k, label in enumerate(SCHEMES)}
        result[name]["direct"] = {
            key: paired(direct_stats[:, 0, q], direct_stats[:, 1 + i, q])
            for q, key in enumerate(["rank", "gap"])
        }
    return result


def dimension_check(m, s, ix):
    b, db = choices(m)
    a, da = sound(s)
    a = a[np.ix_(ix, ix)]
    off = {"none": 0.0, "be": db, "ac": da}
    out = {}
    for dim in (2, 3, 5, 10):
        init = starts(64, dim, seed=474)
        maps = {}
        for nm, d in zip(("choice", "sound"), (b, a), strict=True):
            for tag, amount in off.items():
                dist = shift(d, amount)
                z, loss, t = project(dist, init, False)
                maps[nm, tag] = {
                    "q": qscore(z),
                    "stress": float(loss),
                    "steps": int(t),
                    "max_error": float(np.max(abs(cdist(z, z) - dist))),
                }
        out[str(dim)] = {name: [maps["choice", p], maps["sound", q]] for name, (p, q) in SCHEMES.items()}
    return out


def main():
    phases = ["Validate", "Paired bootstrap", "Dimensions"]
    run = ll.Run("0474 Functional families and distances", phases)
    with run.stage(phases[0]):
        m, raw, fixed, ix = studies()
        orig = single(m.sum(0), raw.sum(0), ix)
        valid = single(m.sum(0), fixed.sum(0), ix)
        out = {"original": orig, "aligned": valid}
        for key, x in (("choice", 32.196), ("sound", 11.587)):
            assert round(orig["saved"][key], 3) == x
    with run.stage(phases[1]) as stage:
        out["boot"] = bootstrap(m, raw, fixed, ix, stage)
    with run.stage(phases[2]):
        out["dimensions"] = dimension_check(m.sum(0), fixed.sum(0), ix)
        (HERE / "results.json").write_text(json.dumps(out, allow_nan=False, indent=1) + "\n")
    return out
