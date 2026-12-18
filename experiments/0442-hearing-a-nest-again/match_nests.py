"""Fixed enrollment by calendar date with a single query sound."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wild_audio as wa  # isort: skip
from collections import Counter, defaultdict
from itertools import permutations

import numpy as np

METHODS = wa.ss.METHODS
DRAWS = 19999


def rank(p):
    diffs = p[:, :, None] - p[:, None, :]
    return (((diffs > 1e-12) + 0.5 * (np.abs(diffs) <= 1e-12)).sum(2) - 0.5) / (p.shape[1] - 1)


def subset_per_id(y, idx, minimum=1, first=False):
    """Return indices in original temporal order."""
    eligible = []
    for k in np.unique(y[idx]):
        ids = idx[y[idx] == k]
        if len(ids) >= minimum:
            eligible.extend(ids[:1] if first else ids)
    return np.sort(np.array(eligible, int))


def valid(d, method):
    if method == "background":
        return d["gap"] >= 0
    if method == "center":
        return d["centered"]
    return np.ones(len(d["name"]), bool)


def fit(d, train, test, method):
    """Full roster available at enrollment, test names never index probabilities."""
    names = np.unique(d["name"][train])
    labels = np.full(len(d["name"]), -1)
    labels[train] = np.searchsorted(names, d["name"][train])
    assert len(names) >= 2 and not set(d["sha"][train]) & set(d["sha"][test])
    p = wa.nm.voice.fit_fold(d, labels, train, test, METHODS[method], len(names))
    assert np.isfinite(p).all() and np.allclose(p.sum(1), 1)
    return names, p


def tables(d, method, reverse=False, minimum=1, one=False, first=False):
    date = d["date"]
    days = np.unique(date)
    ok = valid(d, method)
    out = []
    for i, day in enumerate(days):
        train = subset_per_id(d["name"], np.flatnonzero((date == day) & ok), minimum, one)
        test = np.flatnonzero(ok & ((date < day) if reverse else (date > day)))
        if not len(test) or len(np.unique(d["name"][train])) < 2:
            continue
        names, p = fit(d, train, test, method)
        lookup = {n: d["tree"][j] for n, j in zip(d["name"][train], train, strict=True)}
        for j, query in enumerate(days):
            ix = np.flatnonzero(date[test] == query)
            if not len(ix):
                continue
            birds = d["name"][test[ix]]
            score = p[ix]
            if first:
                keep = np.unique(birds, return_index=True)[1]
                birds = birds[keep]
                score = score[keep]
            out.append((i, j, names, birds, score, lookup))
    return out


def reassign(sets, rng, n):
    """Entry [day][r, i] is the bundle of sounds given the ith identity."""
    return {
        day: np.vstack([np.arange(k), rng.random((n, k)).argsort(axis=1)])
        for day, k in sorted(sets.items())
    }


def collapse(blocks, assignments):
    by_name = defaultdict(list)
    for i, j, loc_a, loc_b, name, m in blocks:
        a = assignments[i][:, loc_a]
        b = assignments[j][:, loc_b]
        by_name[name].append(m[b, a])
    return np.mean([np.mean(seq, axis=0) for seq in by_name.values()], axis=0)


def reference(folds, draws, seed, full=False):
    """Method with all identities on each day. Shuffling an enrollment roster
    just permutes columns because the model is invariant to label names."""
    sizes = {}
    rosters = {}
    blocks = []
    for i, j, names, birds, p, _ in folds:
        newer = np.unique(birds)
        for date, roster in [(i, names), (j, newer)]:
            assert rosters.setdefault(date, list(roster)) == list(roster)
            sizes[date] = len(roster)
        r = rank(p)
        mat = np.array([r[birds == b].mean(0) for b in newer])
        for who in np.intersect1d(names, newer):
            blocks.append((i, j, np.searchsorted(names, who), np.searchsorted(newer, who), who, mat))
    if full:
        # Tiny examples in unit tests only.
        keys = sorted(sizes)
        from itertools import product

        order = list(product(*(permutations(range(sizes[k])) for k in keys)))
        perm = {k: np.array([v[t] for v in order]) for t, k in enumerate(keys)}
    else:
        perm = reassign(sizes, np.random.default_rng(seed), draws)
    result = collapse(blocks, perm)
    return {
        "score": float(result[0]),
        "assignments": len(result),
        "mean": float(result.mean()),
        "at_least": int((result >= result[0] - 1.0e-10).sum()),
        "p": float((result >= result[0] - 1.0e-10).mean()),
        "null_95": np.quantile(result, [0.025, 0.975]).tolist(),
    }


def summarize(folds, restrict=None):
    by_name = defaultdict(list)
    status = Counter()
    for i, j, names, birds, p, tree in folds:
        status["date_pairs"] += 1
        seen = np.isin(birds, names)
        status["known_calls"] += int(seen.sum())
        status["new_calls"] += int((~seen).sum())
        status["known_firsts"] += int((names[p.argmax(1)] == birds).sum())
        for who in np.intersect1d(names, birds):
            a = birds == who
            col = names == who
            rivals = ~col
            if restrict == "tree":
                rivals &= np.array([tree[k] == tree[who] for k in names])
            if restrict == "mutual":
                rivals &= np.isin(names, birds)
            if not rivals.any():
                continue
            delta = p[a][:, col] - p[a][:, rivals]
            value = float(np.mean((delta > 1e-12) + 0.5 * (np.abs(delta) <= 1e-12)))
            tied = (abs(delta) <= 1e-12).sum(1)
            first = float(np.mean((delta.min(1) >= -1e-12) / (1 + tied)))
            by_name[who].append([value, first, 1 / (1 + rivals.sum()), int(a.sum()), int(rivals.sum())])
    if not by_name:
        return {**status, "birds": 0}
    rows = []
    for name in sorted(by_name):
        x = np.array(by_name[name])
        rows.append(
            {
                "date_pairs": len(x),
                "rank": float(x[:, 0].mean()),
                "first": float(x[:, 1].mean()),
                "chance": float(x[:, 2].mean()),
                "queries": int(x[:, 3].sum()),
                "rivals": int(x[:, 4].sum()),
            }
        )
    return {
        **status,
        "birds": len(rows),
        "by_bird": rows,
        "cases": sum(z["date_pairs"] for z in rows),
        "above_half": sum(z["rank"] > 0.5 + 1e-10 for z in rows),
        **{k: float(np.mean([z[k] for z in rows])) for k in ("rank", "first", "chance")},
    }


def score(d, key, site):
    method = key if key in METHODS else "voice"
    folds = tables(
        d,
        method,
        reverse=key == "reverse",
        minimum=3 if key == "minimum" else 1,
        one=key == "one",
        first=key == "first_call",
    )
    res = summarize(folds, key)
    if key == "voice":
        ref = reference(folds, DRAWS, 44101 if site == "A" else 44102)
        assert abs(ref["score"] - res["rank"]) < 1e-10
        res["reference"] = ref
        res["passes"] = res["rank"] >= 0.7 and ref["p"] <= 0.05
    return res


def run(site, st):
    d = wa.read(site)
    keys = [*METHODS, "reverse", "mutual", "tree", "minimum", "one", "first_call"]
    out = {}
    for i, key in enumerate(keys):
        r = score(d, key, site)
        out[key] = r
        print(key, r["birds"], r.get("rank"), r.get("first"), r.get("reference", {}).get("p"))
        st.update(i + 1, len(keys))
    return out
