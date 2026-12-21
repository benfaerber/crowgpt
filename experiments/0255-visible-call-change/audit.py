"""Recompute video contrasts without reusing adjacent or level-skewed windows."""

import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix
from sounds import HERE, Run, bootstrap, by, indices, save, spectra

# isort: split
from compare import pairs

NAMES = ["strong", "reviewed", "generic", "db", "width", "regular", "middle"]


def optimize(i, j, db, caliper=1.0):
    # Each possible pair occupies five consecutive 100 ms slots twice.
    # A single constraint per slot keeps both endpoints unique and disjoint.
    n = len(i)
    m = len(db)
    rows = np.concatenate([x[:, None] + np.arange(5) for x in (i, j)]).ravel()
    cols = np.tile(np.repeat(np.arange(n), 5), 2)
    incidence = coo_matrix((np.ones(len(cols)), (rows, cols)), shape=(m + 4, n)).tocsc()
    cost = np.abs(db[i] - db[j]) / (caliper + 1e-9) / (n + 1) - 1
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected")
        z = milp(
            cost,
            integrality=np.ones(n),
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(incidence, 0, 1),
            options={"mip_rel_gap": 0.0, "time_limit": 15.0, "threads": 1},
        )
    assert z.success, (z.status, z.message)
    k = np.flatnonzero(z.x > 0.5)
    assert np.all(np.diff(np.sort(np.r_[i[k], j[k]])) >= 5)
    return k


def random_sets(i, j, rng, n=300):
    # Equal weight for each maximal greedy selection, then each pair in it.
    z = np.zeros(len(i))
    m = max(max(i), max(j)) + 5
    sizes = []
    for _ in range(n):
        held = np.zeros(m, bool)
        chosen = []
        for p in rng.permutation(len(i)):
            u, v = i[p], j[p]
            if not held[u] and not held[v]:
                held[max(0, u - 4) : u + 5] = True
                held[max(0, v - 4) : v + 5] = True
                chosen.append(p)
        z[chosen] += 1 / len(chosen)
        sizes.append(len(chosen))
    assert np.isclose(sum(z), n)
    return z / n, np.mean(sizes)


def summary(rows):
    if not rows:
        return {"clips": 0}
    v = by(rows, "uploader")
    scores = np.stack([np.mean([r["scores"] for r in z], axis=0) for z in v.values()])
    return {
        "clips": len(rows),
        "groups": len(v),
        "count": sum(r["count"] for r in rows),
        "median_count": np.median([r["count"] for r in rows]),
        **{
            name: {"rank": q.mean(), "ci": bootstrap(q), "wins": sum(q > 0.5 + 1e-10)}
            for name, q in zip(NAMES, scores.T, strict=True)
        },
    }


def circular(r, x):
    # Circular shifts preserve span and internal order except at the seam.
    # Recreate the eligibility check and re-match levels at each offset.
    i, j = indices(r)
    n = len(x)
    rows = []
    for k in range(20, n - 19):
        a, b = (i + k) % n, (j + k) % n
        u, v = np.where(abs(np.subtract.outer(x[a, 3], x[b, 3])) <= 1 + 1e-10)
        if min(len(set(u)), len(set(v))) < 4:
            continue
        rows.append(np.mean(0.5 + 0.5 * np.sign(x[a[u]] - x[b[v]]), axis=0))
    return np.asarray(rows)


def balanced(db, i, j, eps=1.0):
    d = db[i] - db[j]
    keep = abs(d) <= eps + 1e-10
    signs = np.sign(d)
    if min(sum((signs == s) & keep) for s in [1, -1]) < 1:
        return
    w = np.zeros(len(i))
    for s in (1, -1):
        k = (signs == s) & keep
        w[k] = 0.5 / sum(k)
    return w


def audit(g):
    rows = []
    rng = np.random.default_rng(255)
    with Run("0255 Distinct video moments", ["match"]).stage("match") as stage:
        for n, r in enumerate(g, 1):
            p = pairs(r)
            if p is None:
                stage.update(n, len(g))
                continue
            i, j = p
            assert np.allclose(np.diff(r["t"]), 0.1) and np.all(abs(i - j) >= 5)
            db = r["f"]["db"]
            x = np.column_stack([r["f"][s] for s in NAMES])
            scores = 0.5 + 0.5 * np.sign(x[i] - x[j])
            base = {"uploader": r["uploader"], "deck": r["deck"]}

            def append(name, s, count, base=base):
                rows.append(base | {"mode": name, "scores": s, "count": count})

            k = optimize(i, j, db)
            append("optimal", scores[k].mean(0), len(k))
            if len(k) >= 3:
                append("three", scores[k].mean(0), len(k))
            random, nr = random_sets(i, j, rng)
            append("greedy", random @ scores, nr)
            append("original", scores.mean(0), len(i))
            ci = np.bincount(i)[i]
            cj = np.bincount(j)[j]
            w = 0.5 * (1 / (ci * len(set(i))) + 1 / (cj * len(set(j))))
            assert np.isclose(w.sum(), 1.0)
            append("equal_endpoints", w @ scores, len(i))
            for eps in [1.0, 0.5, 0.25, 0.1]:
                w = balanced(db, i, j, eps)
                if w is not None:
                    append("balanced_" + str(eps), w @ scores, sum(w > 0))
            q = circular(r, x)
            if len(q):
                append("aligned", scores.mean(0), len(i))
                append("shift", q.mean(0), len(q))
                append("difference", 0.5 + scores.mean(0) - q.mean(0), len(q))
            stage.update(n, len(g))
    out = {}
    for name, v in by(rows, "mode").items():
        z = summary(v)
        z["decks"] = {k: summary(u) for k, u in by(v, "deck").items()}
        if name == "difference":
            for block in [z, *z["decks"].values()]:
                for field in NAMES:
                    block[field]["rank"] -= 0.5
                    block[field]["ci"] -= 0.5
        out[name] = z
        print(
            name,
            z["clips"],
            z["groups"],
            round(z["count"], 1),
            round(z["strong"]["rank"], 4),
            np.round(z["strong"]["ci"], 3),
            round(z["reviewed"]["rank"], 3),
            flush=True,
        )
    return out


if __name__ == "__main__":
    save(HERE / "audit.json", audit(spectra()))
