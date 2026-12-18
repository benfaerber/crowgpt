"""Compare every pair of reference clips against a later query."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rook_distance as rd  # isort: skip

from collections import defaultdict
from itertools import product

import numpy as np

ma = rd.ma
ms = rd.ms


def jackdaws():
    d = rd.cs.cv.load()
    main = rd.cs.main_groups(d)
    d.update(name=d["y"], sha=d["hash"])
    keep = np.isin(d["name"], main) & ~d["noisy"] & np.isin(d["date"], [5, 6])
    return d, keep


def distance(x, w, i, j, step=1024):
    """Compute all signed distances in batches. Smaller favors a match."""
    y = np.empty((len(i), w.shape[1]))
    for t in range(0, len(i), step):
        ix = slice(t, t + step)
        y[ix] = np.abs(x[i[ix]] - x[j[ix]]) @ w
    return y


def scores(d, p, c, quiet=False, new_queries=False):
    """Construct the union of required query-reference pairs, then drop identifiers."""
    n = len(d["name"])
    pair = np.zeros((n, n), bool)
    for r in c:
        ref = np.concatenate([r.correct, *r.rivals.values()])
        q = np.flatnonzero(d["date"] == r.day[1]) if new_queries else r.query
        pair[np.ix_(q, ref)] = True
    i, j = np.where(pair)
    assert np.all(d["date"][i] > d["date"][j]) and np.all(d["sha"][i] != d["sha"][j])
    x = rd.normalize(d, p)
    w = rd.coefficients(p)
    result = distance(x, w, i, j)
    names = list(rd.METHODS)
    if quiet:
        # Only the labeled American crow files have a unique lower-energy excerpt each.
        assert len(set(d["low_sha"])) == n
        q = rd.normalize(d, p, "low_")
        result = np.column_stack([result, distance(q, w[:, [0, 3]], i, j)])
        names += ["quiet", "quiet_plain"]
    level = d["level"]
    if "channel" in d:
        level = level[np.arange(n), d["channel"]]
    else:
        level = level[:, 0]
    simple = np.column_stack([d["length"][:, 0], level])
    result = np.column_stack([result, np.abs(simple[i] - simple[j])])
    names += ["duration", "level"]
    assert np.isfinite(result).all()
    score = np.full((n, n, len(names)), np.nan)
    score[i, j] = result
    return score, names


def wins(score, q, j, k):
    """Average queries, true references and false references uniformly."""
    a = score[np.ix_(q, j)]
    b = score[np.ix_(q, k)]
    assert np.isfinite(a).all() and np.isfinite(b).all()
    diff = b[:, :, None, :] - a[:, None, :, :]
    return ms.win(diff).mean((0, 1, 2))


def evaluate(score, names, c):
    obs = defaultdict(list)
    count = 0
    for r in c:
        vals = [wins(score, r.query, r.correct, k) for k in r.rivals.values()]
        obs[r.group, r.bird].append(np.mean(vals, axis=0))
        count += len(r.query) * len(r.correct) * sum(map(len, r.rivals.values()))
    if not obs:
        return {"birds": 0, "triples": 0}
    mean, home = ms.hierarchical(obs)
    return {
        "birds": len(obs),
        "blocks": len(home),
        "cases": len(c),
        "triples": count,
        "queries": len(set(np.concatenate([r.query for r in c]))),
        "score": dict(zip(names, mean.tolist(), strict=True)),
        "group_voice": [float(v[0]) for v in home],
        "bird_voice": [float(np.mean(z, axis=0)[0]) for z in obs.values()],
    }


def date_permutation(d, c, score, match):
    """Enumerate correspondence permutations. Reuse the same shuffle everywhere on a day."""
    # Only the whole blocks used by 0444 and two jackdaw groups are enumerated.
    rosters = defaultdict(set)

    def key(t, i):
        return (t, *(d[k][i] for k in match))

    for r in c:
        a, b = r.day
        rosters[key(a, r.correct[0])].update([r.bird, *r.rivals])
        rosters[key(b, r.query[0])].add(r.bird)
    support = set(rosters)
    # Include later-date alternatives even if their identity is new.
    lookup = defaultdict(list)
    for i, (t, bird) in enumerate(zip(d["date"], d["name"], strict=True)):
        k = key(t, i)
        if k in support:
            rosters[k].add(bird)
            lookup[k, bird].append(i)
    order = {k: sorted(birds) for k, birds in sorted(rosters.items())}
    import math

    N = math.prod(math.factorial(len(v)) for v in order.values())
    if N > 600000:
        raise ValueError("too many assignments")
    # For two groups with the same roster, fix the first permutation.
    fixed = len(order) == 2 and len({tuple(v) for v in order.values()}) == 1
    factors = list(order.values())
    perms = {}
    from itertools import permutations

    choices = [list(permutations(range(len(v)))) for v in factors]
    if fixed:
        choices[0] = choices[0][:1]
    full = np.array([sum(t, ()) for t in product(*choices)])
    split = np.cumsum([len(v) for v in factors])[:-1]
    perms.update(zip(order, np.split(full, split, axis=1), strict=True))
    observed = defaultdict(list)
    tables = {}
    for r in c:
        t1, t2 = r.day
        ka = key(t1, r.correct[0])
        kb = key(t2, r.query[0])
        a, b = order[ka], order[kb]
        if (ka, kb) not in tables:
            table = np.empty((len(a), len(b)))
            for i, u in enumerate(a):
                alt = [x for x in a if x != u]
                for j, v in enumerate(b):
                    table[i, j] = np.mean(
                        [
                            wins(score[:, :, :1], lookup[kb, v], lookup[ka, u], lookup[ka, z])[0]
                            for z in alt
                        ]
                    )
            tables[ka, kb] = table
        ix = perms[ka][:, a.index(r.bird)]
        jx = perms[kb][:, b.index(r.bird)]
        observed[r.group, r.bird].append(tables[ka, kb][ix, jx])
    z, _ = ms.hierarchical(observed)
    assert abs(z.mean() - 0.5) < 1.0e-10
    tail = int((z >= z[0] - 1e-10).sum())
    return {
        "arrangements": len(z),
        "fixed_first": fixed,
        "at_least": tail,
        "score": float(z[0]),
        "p": tail / len(z),
    }


def subset(d, use):
    return {k: v[use] for k, v in d.items()}


def compare(d, p, training, name):
    assert not set(d["sha"]) & training
    new = name in ("juvenile", "adult")
    if new:
        primary = ("sex", "territory")
        options = {"primary": primary, "sex": ("sex",), "territory": ("territory",), "all": ()}
        block = "territory"
    else:
        primary = ()
        options = {"primary": primary}
        if name.startswith("wild"):
            options["tree"] = ("tree",)
        block = None
    cases = {k: rd.cases(d, match=v, block=block) for k, v in options.items()}
    if new:
        cases["separate"] = rd.cases(d, include=d["separated"], match=primary, block=block)
    scores_, names = scores(d, p, cases["all" if new else "primary"], quiet=new, new_queries=new)
    out = {k: evaluate(scores_, names, c) for k, c in cases.items()}
    if new or name == "jackdaw":
        obs = out["primary"]["score"]["voice"]
        out["reference"] = date_permutation(d, cases["primary"], scores_, primary)
        assert abs(out["reference"]["score"] - obs) < 1e-10
    if name == "juvenile":
        z = out["primary"]
        assert z["blocks"] == 4 and z["birds"] == 8 and z["cases"] == 17
        out["passes"] = bool(
            obs >= 0.65 and obs > z["score"]["quiet"] and sum(g > 0.5 for g in z["group_voice"]) >= 3
        )
    return out
